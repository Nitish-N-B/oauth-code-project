import os
import secrets
import hashlib
import base64
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import FastAPI, Query, HTTPException, Response, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel
import jwt
from jwt import PyJWT

app = FastAPI()

# In-memory storage
clients: Dict = {}
authorization_codes: Dict = {}
refresh_tokens: Dict = {}

# Client registration
clients["demo-client"] = {
    "client_id": "demo-client",
    "redirectUris": ["http://localhost:4000/callback"],
}

# Load RSA keys
try:
    with open("./private.pem", "r") as f:
        PRIVATE_KEY_PEM = f.read()
    with open("./public.pem", "r") as f:
        PUBLIC_KEY_PEM = f.read()
except FileNotFoundError:
    raise RuntimeError("private.pem and public.pem not found. Please generate them first.")

ISSUER = "http://localhost:3000"
KEY_ID = "demo-key-1"


def base64url(data: bytes) -> str:
    """Encode bytes to base64url string"""
    return base64.urlsafe_b64encode(data).decode('utf-8').rstrip('=')


def sha256_base64url(s: str) -> str:
    """Generate SHA256 hash and return as base64url"""
    hash_obj = hashlib.sha256(s.encode()).digest()
    return base64url(hash_obj)


def generate_code() -> str:
    """Generate a random code"""
    return base64url(secrets.token_bytes(32))


def get_demo_user() -> dict:
    """Return demo user"""
    return {"sub": "alice", "name": "Alice Example", "email": "alice@example.com"}


@app.get("/authorize")
async def authorize(
    response_type: str = Query(...),
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    scope: str = Query(default=""),
    state: Optional[str] = Query(None),
    code_challenge: Optional[str] = Query(None),
    code_challenge_method: Optional[str] = Query(None),
):
    # Basic validation
    client = clients.get(client_id)
    if not client:
        raise HTTPException(status_code=400, detail="Unknown client_id")
    
    if redirect_uri not in client["redirectUris"]:
        raise HTTPException(status_code=400, detail="Invalid redirect_uri")
    
    if response_type != "code":
        raise HTTPException(status_code=400, detail="Only response_type=code supported")
    
    if not code_challenge or code_challenge_method != "S256":
        raise HTTPException(
            status_code=400,
            detail="PKCE required: provide code_challenge and code_challenge_method=S256"
        )
    
    # Get demo user
    user = get_demo_user()
    
    # Generate authorization code
    code = generate_code()
    authorization_codes[code] = {
        "clientId": client_id,
        "redirectUri": redirect_uri,
        "codeChallenge": code_challenge,
        "scope": scope,
        "user": user,
        "expiresAt": datetime.now() + timedelta(minutes=5),
    }
    
    # Build redirect URL
    redirect_url = f"{redirect_uri}?code={code}"
    if state:
        redirect_url += f"&state={state}"
    
    return RedirectResponse(url=redirect_url)


class TokenRequest(BaseModel):
    grant_type: str
    code: Optional[str] = None
    redirect_uri: Optional[str] = None
    client_id: Optional[str] = None
    code_verifier: Optional[str] = None
    refresh_token: Optional[str] = None


@app.post("/token")
async def token(req: TokenRequest):
    if req.grant_type == "authorization_code":
        if not req.code or not req.redirect_uri or not req.client_id or not req.code_verifier:
            raise HTTPException(status_code=400, detail="Missing required parameters")
        
        record = authorization_codes.get(req.code)
        if not record:
            raise HTTPException(status_code=400, detail="invalid_grant")
        
        if record["expiresAt"] < datetime.now():
            authorization_codes.pop(req.code, None)
            raise HTTPException(status_code=400, detail="Code expired")
        
        if record["clientId"] != req.client_id or record["redirectUri"] != req.redirect_uri:
            raise HTTPException(status_code=400, detail="invalid_grant")
        
        # PKCE validation
        computed_challenge = sha256_base64url(req.code_verifier)
        if computed_challenge != record["codeChallenge"]:
            raise HTTPException(status_code=400, detail="PKCE validation failed")
        
        # Remove code (one-time use)
        authorization_codes.pop(req.code)
        
        # Create JWT access token
        now = datetime.utcnow()
        payload = {
            "scope": record["scope"],
            "name": record["user"]["name"],
            "email": record["user"]["email"],
            "iss": ISSUER,
            "aud": req.client_id,
            "sub": record["user"]["sub"],
            "iat": now,
            "exp": now + timedelta(minutes=15),
        }
        
        access_token = jwt.encode(payload, PRIVATE_KEY_PEM, algorithm="RS256", headers={"kid": KEY_ID})
        
        # Generate refresh token
        refresh_token = generate_code()
        refresh_tokens[refresh_token] = {
            "sub": record["user"]["sub"],
            "scope": record["scope"],
            "clientId": req.client_id,
        }
        
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": 900,
            "refresh_token": refresh_token,
            "scope": record["scope"],
        }
    
    elif req.grant_type == "refresh_token":
        if not req.refresh_token or not req.client_id:
            raise HTTPException(status_code=400, detail="Missing required parameters")
        
        record = refresh_tokens.get(req.refresh_token)
        if not record:
            raise HTTPException(status_code=400, detail="invalid_grant")
        
        if record["clientId"] != req.client_id:
            raise HTTPException(status_code=400, detail="invalid_grant")
        
        # Create new JWT access token
        now = datetime.utcnow()
        payload = {
            "scope": record["scope"],
            "iss": ISSUER,
            "aud": req.client_id,
            "sub": record["sub"],
            "iat": now,
            "exp": now + timedelta(minutes=15),
        }
        
        access_token = jwt.encode(payload, PRIVATE_KEY_PEM, algorithm="RS256", headers={"kid": KEY_ID})
        
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": 900,
        }
    
    else:
        raise HTTPException(status_code=400, detail="unsupported_grant_type")


@app.get("/.well-known/jwks.json")
async def jwks():
    """Return JWKS for public key"""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.backends import default_backend
    
    # Load public key
    public_key = serialization.load_pem_public_key(
        PUBLIC_KEY_PEM.encode(),
        backend=default_backend()
    )
    
    # Export to JWK format
    public_numbers = public_key.public_numbers()
    
    n = public_numbers.n
    e = public_numbers.e
    
    # Convert to base64url
    n_bytes = n.to_bytes((n.bit_length() + 7) // 8, byteorder='big')
    e_bytes = e.to_bytes((e.bit_length() + 7) // 8, byteorder='big')
    
    jwk = {
        "kty": "RSA",
        "use": "sig",
        "kid": KEY_ID,
        "n": base64url(n_bytes),
        "e": base64url(e_bytes),
        "alg": "RS256",
    }
    
    return {"keys": [jwk]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
