#!/bin/bash

# Setup script for OAuth 2.0 Authorization Code + PKCE Flow - Python FastAPI

set -e

echo "========================================="
echo "OAuth 2.0 Setup Script (Python FastAPI)"
echo "========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version

echo ""
echo "Step 1: Generating RSA keys..."
cd auth-server
python3 generate_keys.py
cd ..

echo ""
echo "Step 2: Installing dependencies..."

echo "  → Installing auth-server dependencies..."
cd auth-server
pip install -r requirements.txt > /dev/null
cd ..

echo "  → Installing client-app dependencies..."
cd client-app
pip install -r requirements.txt > /dev/null
cd ..

echo "  → Installing resource-server dependencies..."
cd resource-server
pip install -r requirements.txt > /dev/null
cd ..

echo ""
echo "========================================="
echo "✓ Setup complete!"
echo "========================================="
echo ""
echo "To start the services, run in separate terminals:"
echo ""
echo "Terminal 1 (Auth Server):"
echo "  cd auth-server && python3 -m uvicorn main:app --reload --port 3000"
echo ""
echo "Terminal 2 (Client App):"
echo "  cd client-app && python3 -m uvicorn main:app --reload --port 4000"
echo ""
echo "Terminal 3 (Resource Server):"
echo "  cd resource-server && python3 -m uvicorn main:app --reload --port 5000"
echo ""
echo "Then visit: http://localhost:4000"
