# OAuth 2.0 Authorization Code + PKCE Flow - Python FastAPI

This is a Python FastAPI implementation of an OAuth 2.0 Authorization Code flow with PKCE (Proof Key for Code Exchange). It consists of three services:

- **auth-server**: Authorization server (port 3000)
- **client-app**: OAuth client application (port 4000)
- **resource-server**: Protected resource server (port 5000)

## Setup Instructions

### Prerequisites
- Python 3.8+
- pip

### Step 1: Generate RSA Keys

Navigate to the auth-server directory and generate RSA key pair for JWT signing:

```bash
cd auth-server
python3 generate_keys.py
```

This will create `private.pem` and `public.pem` files in the auth-server directory.

### Step 2: Install Dependencies

Install dependencies for each service:

```bash
# Auth Server
cd auth-server
pip install -r requirements.txt

# Client App
cd ../client-app
pip install -r requirements.txt

# Resource Server
cd ../resource-server
pip install -r requirements.txt
```

### Step 3: Run the Services

Open three terminal windows and start each service:

**Terminal 1 - Auth Server:**
```bash
cd auth-server
python3 -m uvicorn main:app --reload --port 3000
```

**Terminal 2 - Client App:**
```bash
cd client-app
python3 -m uvicorn main:app --reload --port 4000
```

**Terminal 3 - Resource Server:**
```bash
cd resource-server
python3 -m uvicorn main:app --reload --port 5000
```

## Testing the Flow

1. Open your browser and navigate to: `http://localhost:4000`
2. Click "Login" button
3. You'll be redirected to the auth server
4. The auth server will auto-approve and redirect back with an authorization code
5. The client app exchanges the code for tokens
6. You'll be redirected to `/profile` which calls the protected API
7. The resource server validates your JWT and returns profile data

## API Endpoints

### Auth Server (http://localhost:3000)

- `GET /authorize` - OAuth authorization endpoint
- `POST /token` - Token endpoint (authorization_code, refresh_token grants)
- `GET /.well-known/jwks.json` - JWKS endpoint for public keys

### Client App (http://localhost:4000)

- `GET /` - Home page with login link
- `GET /login` - Initiates OAuth flow
- `GET /callback` - OAuth callback (handles authorization code)
- `GET /profile` - Protected route showing user profile
- `GET /refresh` - Refresh access token

### Resource Server (http://localhost:5000)

- `GET /api/profile` - Protected endpoint requiring valid JWT and "api.read" scope

## OAuth Flow Details

### Authorization Code Flow with PKCE

1. **Client generates PKCE parameters**
   - Generates `code_verifier` (random 32 bytes)
   - Computes `code_challenge` = SHA256(code_verifier) in base64url

2. **User initiates login**
   - Redirects to `/authorize` with:
     - `response_type=code`
     - `client_id=demo-client`
     - `redirect_uri=http://localhost:4000/callback`
     - `scope=api.read openid profile email`
     - `code_challenge` & `code_challenge_method=S256`

3. **Auth Server grants code**
   - Validates client and redirect URI
   - Generates authorization code
   - Redirects to callback with code

4. **Client exchanges code for tokens**
   - Sends POST to `/token` with:
     - `grant_type=authorization_code`
     - `code` (authorization code)
     - `code_verifier` (for PKCE validation)
   - Receives `access_token` (JWT) and `refresh_token`

5. **Client accesses protected API**
   - Sends request to `/api/profile` with:
     - `Authorization: Bearer <access_token>`
   - Resource server validates JWT
   - Returns protected data

## Token Details

### Access Token (JWT)

```json
{
  "scope": "api.read openid profile email",
  "name": "Alice Example",
  "email": "alice@example.com",
  "iss": "http://localhost:3000",
  "aud": "demo-client",
  "sub": "alice",
  "iat": 1234567890,
  "exp": 1234568790
}
```

**Expiration**: 15 minutes

### Refresh Token

- Random token stored server-side
- Can be exchanged for new access tokens
- No expiration in this demo (production should add expiration)

## Security Features

- ✓ PKCE (Proof Key for Code Exchange) - prevents authorization code interception
- ✓ RS256 JWT signing - uses RSA key pair
- ✓ HTTPOnly cookies/session storage - prevents XSS access to tokens
- ✓ State parameter - prevents CSRF attacks
- ✓ Scope validation - ensures token has required permissions
- ✓ JWT validation - verifies signature and claims
- ✓ JWKS endpoint - allows resource servers to fetch public keys

## Project Structure

```
oauth-code-project/
├── auth-server/
│   ├── main.py              # FastAPI auth server
│   ├── requirements.txt      # Python dependencies
│   ├── generate_keys.py      # Script to generate RSA keys
│   ├── private.pem          # RSA private key (generated)
│   └── public.pem           # RSA public key (generated)
├── client-app/
│   ├── main.py              # FastAPI client application
│   └── requirements.txt      # Python dependencies
├── resource-server/
│   ├── main.py              # FastAPI resource server
│   └── requirements.txt      # Python dependencies
└── README.md
```

## Notes

- This is a **tutorial implementation** for learning OAuth 2.0
- Uses in-memory storage (not persistent)
- Demo user is auto-logged in (production should have login UI)
- Auto-consents to scopes (production should show consent UI)
- For production, implement proper:
  - User authentication
  - Consent screens
  - Database storage
  - HTTPS enforcement
  - Rate limiting
  - Token revocation
