#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration - Development Ports
BACKEND_PORT=8001
FRONTEND_PORT=3000

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}      Claude Chat App - Development Mode (Custom Ports)       ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""

# Kill any existing processes on these ports
lsof -ti:$BACKEND_PORT | xargs kill -9 2>/dev/null
lsof -ti:$FRONTEND_PORT | xargs kill -9 2>/dev/null

# Start backend in a new terminal (macOS)
if [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell application \"Terminal\" to do script \"cd $(pwd)/backend && source venv/bin/activate && uvicorn main:app --reload --host 0.0.0.0 --port $BACKEND_PORT\""
    echo -e "${GREEN}[✓]${NC} Backend starting in new terminal on port $BACKEND_PORT"
else
    # Linux - use gnome-terminal or xterm
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd $(pwd)/backend && source venv/bin/activate && uvicorn main:app --reload --host 0.0.0.0 --port $BACKEND_PORT; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd $(pwd)/backend && source venv/bin/activate && uvicorn main:app --reload --host 0.0.0.0 --port $BACKEND_PORT; bash" &
    else
        # Fallback to background process
        cd backend && source venv/bin/activate && uvicorn main:app --reload --host 0.0.0.0 --port $BACKEND_PORT &
        cd ..
    fi
    echo -e "${GREEN}[✓]${NC} Backend starting on port $BACKEND_PORT"
fi

sleep 2

# Start frontend in a new terminal (macOS)
if [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell application \"Terminal\" to do script \"cd $(pwd)/frontend && npm run dev -- --port $FRONTEND_PORT --host 0.0.0.0\""
    echo -e "${GREEN}[✓]${NC} Frontend starting in new terminal on port $FRONTEND_PORT"
else
    # Linux - use gnome-terminal or xterm
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd $(pwd)/frontend && npm run dev -- --port $FRONTEND_PORT --host 0.0.0.0; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd $(pwd)/frontend && npm run dev -- --port $FRONTEND_PORT --host 0.0.0.0; bash" &
    else
        # Fallback to background process
        cd frontend && npm run dev -- --port $FRONTEND_PORT --host 0.0.0.0 &
        cd ..
    fi
    echo -e "${GREEN}[✓]${NC} Frontend starting on port $FRONTEND_PORT"
fi

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}              Development Servers Starting                    ${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "Frontend: ${GREEN}http://localhost:$FRONTEND_PORT${NC}"
echo -e "Backend API: ${GREEN}http://localhost:$BACKEND_PORT${NC}"
echo -e "Backend Docs: ${GREEN}http://localhost:$BACKEND_PORT/docs${NC}"
echo ""
echo -e "${YELLOW}Note: Servers are running in separate terminals${NC}"
echo -e "${YELLOW}Close terminal windows to stop servers${NC}"
echo ""