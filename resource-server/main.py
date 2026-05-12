from fastapi import FastAPI, Depends, HTTPException, Header
from typing import Optional
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
import httpx
import base64

app = FastAPI()

ISSUER = "http://localhost:3000"
AUDIENCE = "demo-client"
JWKS_URL = "http://localhost:3000/.well-known/jwks.json"

# Cache for JWKS
jwks_cache = None


async def get_jwks():
    """Fetch and cache JWKS"""
    global jwks_cache
    if jwks_cache is None:
        async with httpx.AsyncClient() as client:
            response = await client.get(JWKS_URL)
            jwks_cache = response.json()
    return jwks_cache


def get_public_key_from_jwk(jwk: dict):
    """Convert JWK to public key"""
    from cryptography.hazmat.primitives.asymmetric import rsa
    
    n = int.from_bytes(base64.urlsafe_b64decode(jwk['n'] + '=='), 'big')
    e = int.from_bytes(base64.urlsafe_b64decode(jwk['e'] + '=='), 'big')
    
    public_numbers = rsa.RSAPublicNumbers(e, n)
    public_key = public_numbers.public_key(default_backend())
    return public_key


async def require_auth(authorization: Optional[str] = Header(None)):
    """Dependency to validate JWT token"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing_token")
    
    token = authorization.replace("Bearer ", "")
    
    try:
        # Get JWKS
        jwks = await get_jwks()
        
        # Decode token without verification first to get kid
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        
        # Find the key with matching kid
        key = None
        for jwk in jwks.get("keys", []):
            if jwk.get("kid") == kid:
                key = jwk
                break
        
        if not key:
            raise HTTPException(status_code=401, detail="invalid_token")
        
        # Get public key
        public_key = get_public_key_from_jwk(key)
        
        # Verify and decode token
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
        )
        
        return payload
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail="invalid_token")


def require_scope(scope: str):
    """Dependency to check if token has required scope"""
    async def check_scope(user: dict = Depends(require_auth)):
        scopes = (user.get("scope", "") or "").split(" ")
        if scope not in scopes:
            raise HTTPException(status_code=403, detail="insufficient_scope")
        return user
    return check_scope


@app.get("/api/profile")
async def profile(user: dict = Depends(require_scope("api.read"))):
    """Protected endpoint that returns user profile"""
    return {
        "message": "Protected profile data",
        "user": {
            "sub": user.get("sub"),
            "name": user.get("name"),
            "email": user.get("email"),
            "scope": user.get("scope"),
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
