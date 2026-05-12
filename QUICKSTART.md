# Quick Start Guide

## One-Command Setup

Run the setup script to install all dependencies and generate keys:

```bash
chmod +x setup.sh
./setup.sh
```

## Running the Services

### Option 1: Individual Terminals (Recommended for Development)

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

### Option 2: Docker Compose (Coming Soon)

Create a `docker-compose.yml` for production-like deployment.

## Testing the OAuth Flow

1. **Open your browser**: Visit `http://localhost:4000`
2. **Click "Login"**: This starts the OAuth flow
3. **You'll see**:
   - Redirect to auth server
   - Auto-approval (demo only)
   - Redirect back to client
   - Exchange of authorization code for tokens
   - Redirect to `/profile`
   - API call to resource server showing your profile

## Troubleshooting

### Port Already in Use

```bash
# Kill process on port 3000 (auth-server)
lsof -ti:3000 | xargs kill -9

# Kill process on port 4000 (client-app)
lsof -ti:4000 | xargs kill -9

# Kill process on port 5000 (resource-server)
lsof -ti:5000 | xargs kill -9
```

### Missing Dependencies

```bash
# Reinstall dependencies
pip install -r auth-server/requirements.txt
pip install -r client-app/requirements.txt
pip install -r resource-server/requirements.txt
```

### Missing RSA Keys

```bash
cd auth-server
python3 generate_keys.py
```

### Import Errors

Make sure you're using Python 3.8+:
```bash
python3 --version
```

## Project Files

- `auth-server/main.py` - Authorization server (JWT generation, PKCE validation)
- `auth-server/generate_keys.py` - Script to generate RSA key pair
- `auth-server/requirements.txt` - Dependencies for auth server
- `client-app/main.py` - OAuth client application
- `client-app/requirements.txt` - Dependencies for client app
- `resource-server/main.py` - Protected resource server
- `resource-server/requirements.txt` - Dependencies for resource server
- `README.md` - Full documentation
- `IMPLEMENTATION.md` - Detailed implementation guide
- `setup.sh` - Automated setup script

## Environment Variables (Optional)

You can customize ports by modifying the code:

```python
# In each main.py file, change:
uvicorn.run(app, host="0.0.0.0", port=3000)  # Change port here
```

## Next Steps

1. ✓ Set up services
2. ✓ Test OAuth flow
3. → Add database (replace in-memory storage)
4. → Add user authentication
5. → Add consent screen
6. → Deploy to production with HTTPS

## Documentation

- [README.md](README.md) - Project overview and API documentation
- [IMPLEMENTATION.md](IMPLEMENTATION.md) - Technical implementation details
- [setup.sh](setup.sh) - Automated setup script

## Notes

- This is a **learning implementation** for understanding OAuth 2.0
- Uses in-memory storage (not persistent across restarts)
- Demo user is auto-logged in
- For production: implement proper database, authentication, and HTTPS
