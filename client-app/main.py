import secrets
import hashlib
import base64
from typing import Optional
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
import httpx
from starlette.middleware.sessions import SessionMiddleware

app = FastAPI()

# Add session middleware for storing state
app.add_middleware(SessionMiddleware, secret_key="demo-secret-key")

AUTH_SERVER = "http://localhost:3000"
RESOURCE_SERVER = "http://localhost:5000"

CLIENT_ID = "demo-client"
REDIRECT_URI = "http://localhost:4000/callback"


def base64url(data: bytes) -> str:
    """Encode bytes to base64url string"""
    return base64.urlsafe_b64encode(data).decode('utf-8').rstrip('=')


def generate_verifier() -> str:
    """Generate PKCE code verifier"""
    return base64url(secrets.token_bytes(32))


def code_challenge_s256(verifier: str) -> str:
    """Generate PKCE code challenge"""
    hash_obj = hashlib.sha256(verifier.encode()).digest()
    return base64url(hash_obj)


def generate_state() -> str:
    """Generate state parameter"""
    return base64url(secrets.token_bytes(16))


@app.get("/", response_class=HTMLResponse)
async def index():
    return """
    <h2>Client App</h2>
    <p>This app uses Authorization Code + PKCE.</p>
    <a href="/login">Login</a>
    """


@app.get("/login")
async def login(request: Request):
    code_verifier = generate_verifier()
    code_challenge = code_challenge_s256(code_verifier)
    state = generate_state()
    
    # Store verifier & state in session
    request.session["code_verifier"] = code_verifier
    request.session["oauth_state"] = state
    
    # Build authorization URL
    authorize_url = (
        f"{AUTH_SERVER}/authorize?"
        f"response_type=code&"
        f"client_id={CLIENT_ID}&"
        f"redirect_uri={REDIRECT_URI}&"
        f"scope=api.read openid profile email&"
        f"state={state}&"
        f"code_challenge={code_challenge}&"
        f"code_challenge_method=S256"
    )
    
    return RedirectResponse(url=authorize_url)


@app.get("/callback")
async def callback(request: Request, code: Optional[str] = None, state: Optional[str] = None):
    if not code:
        return {"error": "Missing authorization code"}
    
    session_state = request.session.get("oauth_state")
    if state != session_state:
        return {"error": "Invalid state"}
    
    code_verifier = request.session.get("code_verifier")
    
    # Exchange code for token
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            f"{AUTH_SERVER}/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": CLIENT_ID,
                "code_verifier": code_verifier,
            },
        )
    
    if token_response.status_code != 200:
        return {"error": "Token exchange failed", "details": token_response.text}
    
    token_data = token_response.json()
    
    # Store tokens in session
    request.session["access_token"] = token_data["access_token"]
    request.session["refresh_token"] = token_data["refresh_token"]
    
    # Clear OAuth-only session data
    request.session.pop("code_verifier", None)
    request.session.pop("oauth_state", None)
    
    return RedirectResponse(url="/profile")


@app.get("/profile", response_class=HTMLResponse)
async def profile(request: Request):
    access_token = request.session.get("access_token")
    if not access_token:
        return RedirectResponse(url="/")
    
    try:
        async with httpx.AsyncClient() as client:
            api_response = await client.get(
                f"{RESOURCE_SERVER}/api/profile",
                headers={"Authorization": f"Bearer {access_token}"},
            )
        
        if api_response.status_code == 200:
            import json
            profile_data = json.dumps(api_response.json(), indent=2)
            return f"<pre>{profile_data}</pre>"
        else:
            return f"<p>API call failed: {api_response.text}</p>"
    except Exception as e:
        return f"<p>Error: {str(e)}</p>"


@app.get("/refresh", response_class=HTMLResponse)
async def refresh(request: Request):
    refresh_token = request.session.get("refresh_token")
    if not refresh_token:
        return RedirectResponse(url="/")
    
    try:
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                f"{AUTH_SERVER}/token",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": CLIENT_ID,
                },
            )
        
        if token_response.status_code == 200:
            token_data = token_response.json()
            request.session["access_token"] = token_data["access_token"]
            
            return """
            <h3>Refreshed Access Token!</h3>
            <a href="/profile">Call Protected API Again</a>
            """
        else:
            return f"<p>Token refresh failed: {token_response.text}</p>"
    except Exception as e:
        return f"<p>Error: {str(e)}</p>"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=4000)
