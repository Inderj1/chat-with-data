#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[i]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

echo -e "${RED}════════════════════════════════════════════════════════════${NC}"
echo -e "${RED}         Claude Chat App - Stopping Services                  ${NC}"
echo -e "${RED}════════════════════════════════════════════════════════════${NC}"
echo ""

# Kill processes on specific ports
kill_port() {
    local port=$1
    local service=$2
    
    if lsof -i:$port >/dev/null 2>&1; then
        print_info "Stopping $service on port $port..."
        lsof -ti:$port | xargs kill -9 2>/dev/null
        sleep 1
        print_status "$service stopped"
    else
        print_info "$service not running on port $port"
    fi
}

# Stop frontend (Vite)
kill_port 5173 "Frontend"
kill_port 5174 "Frontend (alternate)"

# Stop backend (FastAPI)
kill_port 8000 "Backend"
kill_port 8001 "Backend (alternate)"

# Ask about Docker services
echo ""
read -p "Stop Docker services (Redis, Elasticsearch, Weaviate)? [y/N] " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if command -v docker &> /dev/null && docker info >/dev/null 2>&1; then
        print_info "Stopping Docker services..."
        docker-compose down >/dev/null 2>&1
        print_status "Docker services stopped"
    else
        print_warning "Docker not running or not installed"
    fi
else
    print_info "Docker services left running"
fi

# Clean up log files
echo ""
read -p "Clean up log files? [y/N] " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [ -f "backend/backend.log" ]; then
        rm backend/backend.log
        print_status "Removed backend.log"
    fi
    if [ -f "frontend/frontend.log" ]; then
        rm frontend/frontend.log
        print_status "Removed frontend.log"
    fi
fi

echo ""
print_status "All services stopped successfully!"
echo ""