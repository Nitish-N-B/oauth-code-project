#!/bin/bash

# This script activates the virtual environment and shows instructions
# Run from the project root directory

cd "$(dirname "$0")"

echo ""
echo "🔧 Activating Virtual Environment..."
source venv/bin/activate

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                 ✅ ENVIRONMENT ACTIVATED!                      ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "📚 Installed Packages:"
echo ""
pip list | head -20
echo "... and more (21 total packages)"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🚀 READY TO RUN!"
echo ""
echo "Open 3 new terminal windows and run these commands:"
echo ""
echo "  Terminal 1 - Auth Server (Port 3000):"
echo "    cd auth-server"
echo "    python -m uvicorn main:app --reload --port 3000"
echo ""
echo "  Terminal 2 - Client App (Port 4000):"
echo "    cd client-app"
echo "    python -m uvicorn main:app --reload --port 4000"
echo ""
echo "  Terminal 3 - Resource Server (Port 5000):"
echo "    cd resource-server"
echo "    python -m uvicorn main:app --reload --port 5000"
echo ""
echo "Then visit:"
echo "  http://localhost:4000"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "💡 Pro Tip: Use 'deactivate' to exit the virtual environment"
echo ""
