#!/bin/bash
# Quick activation script for the virtual environment

source venv/bin/activate
echo "✅ Virtual environment activated!"
echo ""
echo "Installed packages:"
pip list | head -10
echo "..."
echo ""
echo "Ready to run services:"
echo "  • cd auth-server && python -m uvicorn main:app --reload --port 3000"
echo "  • cd client-app && python -m uvicorn main:app --reload --port 4000"
echo "  • cd resource-server && python -m uvicorn main:app --reload --port 5000"
