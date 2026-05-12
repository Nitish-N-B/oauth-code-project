# Python FastAPI OAuth 2.0 - Implementation Guide

## Overview

This is a Python FastAPI implementation of the OAuth 2.0 Authorization Code flow with PKCE. It demonstrates:

- Authorization server with JWT token generation
- OAuth client with authorization code flow
- Resource server with JWT validation
- PKCE (Proof Key for Code Exchange) for enhanced security

## Comparison with Node.js Version

| Feature | Node.js (Express) | Python (FastAPI) |
|---------|-----------------|-----------------|
| Framework | Express.js | FastAPI |
| JWT Library | jose | PyJWT + cryptography |
| Crypto | crypto module | cryptography |
| HTTP Client | axios | httpx (async) |
| Session Management | express-session/cookies | starlette SessionMiddleware |
| Server | http module | uvicorn |

## Project Architecture

### Auth Server (port 3000)

**File**: `auth-server/main.py`

Key components:
- **In-memory storage**: Stores clients, authorization codes, and refresh tokens
- **Endpoints**:
  - `GET /authorize` - OAuth authorization endpoint
  - `POST /token` - Token exchange endpoint
  - `GET /.well-known/jwks.json` - JWKS endpoint

**Key Functions**:
- `base64url()` - Base64url encoding helper
- `sha256_base64url()` - PKCE challenge generation
- `generate_code()` - Random code generation
- `authorize()` - Handles authorization requests
- `token()` - Exchanges authorization code for JWT tokens
- `jwks()` - Returns public key in JWKS format

**Flows**:
1. **Authorization Code Flow**:
   - Client requests auth code with PKCE challenge
   - User auto-approved (demo only)
   - Code stored with 5-minute expiration
   - Code redirected to client

2. **Token Exchange**:
   - Client exchanges code + code_verifier
   - PKCE validation: SHA256(verifier) == challenge
   - JWT access token generated (15-min expiry)
   - Refresh token generated

3. **Refresh Token Flow**:
   - Client sends refresh token
   - New access token generated
   - Refresh token remains valid

### Client App (port 4000)

**File**: `client-app/main.py`

Key components:
- **Session middleware**: Stores code_verifier, state, and tokens
- **Endpoints**:
  - `GET /` - Home page
  - `GET /login` - Initiates OAuth flow
  - `GET /callback` - OAuth callback
  - `GET /profile` - Protected route
  - `GET /refresh` - Token refresh

**Key Functions**:
- `generate_verifier()` - PKCE verifier (32 random bytes)
- `code_challenge_s256()` - PKCE challenge (SHA256)
- `generate_state()` - State parameter for CSRF protection

**Flow**:
1. User clicks "Login"
2. PKCE verifier and state generated
3. Stored in session and redirected to auth server
4. Auth server redirects back with code
5. Client exchanges code for tokens
6. Tokens stored in session
7. Redirected to /profile which calls protected API

### Resource Server (port 5000)

**File**: `resource-server/main.py`

Key components:
- **JWT validation**: Verifies signatures against JWKS
- **Scope checking**: Validates required scopes
- **Protected endpoints**:
  - `GET /api/profile` - Returns user profile (requires `api.read` scope)

**Key Functions**:
- `get_jwks()` - Fetches and caches public keys
- `get_public_key_from_jwk()` - Converts JWK to RSA public key
- `require_auth()` - Dependency for JWT validation
- `require_scope()` - Dependency for scope validation

**Validation Steps**:
1. Extract token from Authorization header
2. Fetch JWKS from auth server
3. Find key with matching `kid`
4. Decode token with signature verification
5. Validate issuer and audience claims
6. Check required scopes
7. Return protected data

## Key Differences from Node.js Implementation

### 1. JWT Handling

**Node.js (jose)**:
```javascript
const accessToken = await new SignJWT({...})
  .setProtectedHeader({ alg: "RS256", kid: KEY_ID })
  .setIssuer(ISSUER)
  .sign(privateKey);
```

**Python (PyJWT)**:
```python
payload = {
    "iss": ISSUER,
    "aud": client_id,
    "exp": datetime.utcnow() + timedelta(minutes=15),
    ...
}
access_token = jwt.encode(payload, PRIVATE_KEY_PEM, algorithm="RS256", headers={"kid": KEY_ID})
```

### 2. Session Management

**Node.js**: Uses `cookie-parser` middleware and stores data in cookies

**Python**: Uses Starlette's `SessionMiddleware` which stores session data server-side

```python
app.add_middleware(SessionMiddleware, secret_key="demo-secret-key")
request.session["access_token"] = token_data["access_token"]
```

### 3. HTTP Requests

**Node.js**: axios with URL-encoded data
```javascript
await axios.post(url, new URLSearchParams({...}).toString())
```

**Python**: httpx with form data
```python
async with httpx.AsyncClient() as client:
    await client.post(url, data={...})
```

### 4. JWKS Generation

**Node.js**: Uses jose library's `exportJWK()`

**Python**: Manual JWK generation from RSA public key
```python
n_bytes = public_numbers.n.to_bytes((public_numbers.n.bit_length() + 7) // 8, byteorder='big')
e_bytes = public_numbers.e.to_bytes((public_numbers.e.bit_length() + 7) // 8, byteorder='big')
```

## Dependencies

### Auth Server
- **fastapi**: Web framework
- **uvicorn**: ASGI server
- **PyJWT**: JWT encoding/decoding
- **cryptography**: RSA key handling

### Client App
- **fastapi**: Web framework
- **uvicorn**: ASGI server
- **httpx**: Async HTTP client
- **starlette**: Session middleware

### Resource Server
- **fastapi**: Web framework
- **uvicorn**: ASGI server
- **PyJWT**: JWT validation
- **cryptography**: RSA key handling
- **httpx**: JWKS fetching

## Security Considerations

### Implemented
✓ PKCE prevents authorization code interception attacks
✓ State parameter prevents CSRF attacks
✓ HTTPOnly session storage prevents XSS token theft
✓ RS256 JWT signing provides non-repudiation
✓ JWT expiration limits token lifetime
✓ Scope validation ensures proper permissions

### Production Recommendations
- Replace in-memory storage with database
- Implement proper user authentication
- Add user consent screens
- Enable HTTPS/TLS everywhere
- Implement rate limiting
- Add token revocation mechanism
- Use secure session store (Redis, database)
- Implement proper error handling
- Add logging and monitoring
- Validate all inputs thoroughly
- Use environment variables for secrets

## Testing the Implementation

### 1. Manual Testing
```bash
# Terminal 1
cd auth-server && python3 -m uvicorn main:app --reload --port 3000

# Terminal 2
cd client-app && python3 -m uvicorn main:app --reload --port 4000

# Terminal 3
cd resource-server && python3 -m uvicorn main:app --reload --port 5000

# Open browser: http://localhost:4000
```

### 2. API Testing with curl

**Get JWKS**:
```bash
curl http://localhost:3000/.well-known/jwks.json
```

**Get authorization code** (with PKCE):
```bash
# Generate PKCE parameters
VERIFIER=$(python3 -c "import secrets, base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip('='))")
CHALLENGE=$(python3 -c "import sys, hashlib, base64; print(base64.urlsafe_b64encode(hashlib.sha256(sys.argv[1].encode()).digest()).decode().rstrip('='))" "$VERIFIER")

curl "http://localhost:3000/authorize?response_type=code&client_id=demo-client&redirect_uri=http://localhost:4000/callback&scope=api.read&code_challenge=$CHALLENGE&code_challenge_method=S256"
```

## Extending the Implementation

### Adding a New Scope
1. Modify client app to request new scope
2. Add scope to authorization code storage
3. Include scope in JWT payload
4. Add `require_scope()` check to resource endpoints

### Adding a New Protected Endpoint
```python
@app.get("/api/protected")
async def protected_route(user: dict = Depends(require_scope("new.scope"))):
    return {"data": "protected", "user": user}
```

### Adding Database Storage
Replace in-memory dictionaries with database:
```python
from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Define models and replace dict operations
```

### Adding User Authentication
Add login endpoint that validates credentials before issuing authorization code:
```python
@app.post("/login")
async def login(username: str, password: str):
    # Validate credentials
    if validate_user(username, password):
        # Issue authorization code
        pass
```
