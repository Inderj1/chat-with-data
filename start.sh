#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKEND_PORT=8000
FRONTEND_PORT=5173
REDIS_PORT=6379
ELASTICSEARCH_PORT=9200
WEAVIATE_PORT=8080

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

# Function to check if a port is available
check_port() {
    local port=$1
    if lsof -i:$port >/dev/null 2>&1; then
        return 1
    else
        return 0
    fi
}

# Function to kill process on port
kill_port() {
    local port=$1
    if lsof -i:$port >/dev/null 2>&1; then
        print_warning "Killing process on port $port"
        lsof -ti:$port | xargs kill -9 2>/dev/null
        sleep 2
    fi
}

# Function to wait for service
wait_for_service() {
    local port=$1
    local service=$2
    local max_attempts=30
    local attempt=0
    
    print_info "Waiting for $service to start on port $port..."
    
    while [ $attempt -lt $max_attempts ]; do
        if lsof -i:$port >/dev/null 2>&1; then
            print_status "$service is ready on port $port"
            return 0
        fi
        sleep 1
        attempt=$((attempt + 1))
    done
    
    print_error "$service failed to start on port $port"
    return 1
}

# Clean up function
cleanup() {
    print_info "Shutting down services..."
    
    # Kill backend
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
        print_status "Backend stopped"
    fi
    
    # Kill frontend
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
        print_status "Frontend stopped"
    fi
    
    # Stop Docker services if started by this script
    if [ "$DOCKER_STARTED" = true ]; then
        print_info "Stopping Docker services..."
        docker-compose down >/dev/null 2>&1
        print_status "Docker services stopped"
    fi
    
    exit 0
}

# Trap CTRL+C
trap cleanup INT

echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}         Claude Chat App - Starting Services                  ${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""

# Check if running on macOS or Linux
if [[ "$OSTYPE" == "darwin"* ]]; then
    print_info "Running on macOS"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    print_info "Running on Linux"
else
    print_warning "Unknown OS: $OSTYPE"
fi

# Check prerequisites
print_info "Checking prerequisites..."

# Check Python
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed"
    exit 1
fi
print_status "Python 3 found: $(python3 --version)"

# Check Node.js
if ! command -v node &> /dev/null; then
    print_error "Node.js is not installed"
    exit 1
fi
print_status "Node.js found: $(node --version)"

# Check npm
if ! command -v npm &> /dev/null; then
    print_error "npm is not installed"
    exit 1
fi
print_status "npm found: $(npm --version)"

# Check Docker
DOCKER_STARTED=false
if command -v docker &> /dev/null; then
    print_status "Docker found: $(docker --version | cut -d' ' -f3 | tr -d ',')"
    
    # Check if Docker daemon is running
    if docker info >/dev/null 2>&1; then
        print_status "Docker daemon is running"
        
        # Start Docker services
        print_info "Starting Docker services (Redis, Elasticsearch, Weaviate)..."
        docker-compose up -d >/dev/null 2>&1
        DOCKER_STARTED=true
        
        # Wait for services
        sleep 5
        
        # Check Redis
        if docker-compose ps | grep -q "redis.*Up"; then
            print_status "Redis is running in Docker"
        else
            print_warning "Redis is not running in Docker"
        fi
        
        # Check Elasticsearch
        if docker-compose ps | grep -q "elasticsearch.*Up"; then
            print_status "Elasticsearch is running in Docker"
        else
            print_warning "Elasticsearch is not running in Docker"
        fi
        
        # Check Weaviate
        if docker-compose ps | grep -q "weaviate.*Up"; then
            print_status "Weaviate is running in Docker"
        else
            print_warning "Weaviate is not running in Docker"
        fi
    else
        print_warning "Docker daemon is not running. Services will run without Docker containers."
        print_info "You can start Docker and run: docker-compose up -d"
    fi
else
    print_warning "Docker not found. Running without container services."
    print_info "Install Docker for Redis, Elasticsearch, and Weaviate support"
fi

echo ""
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}                    Setting up Backend                        ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""

cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_info "Creating Python virtual environment..."
    python3 -m venv venv
    print_status "Virtual environment created"
fi

# Activate virtual environment
print_info "Activating virtual environment..."
source venv/bin/activate

# Check if dependencies are installed
if ! python -c "import fastapi" 2>/dev/null; then
    print_info "Installing Python dependencies..."
    pip install -r requirements.txt >/dev/null 2>&1
    print_status "Python dependencies installed"
else
    print_status "Python dependencies already installed"
fi

# Check for .env file
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        print_warning "No .env file found. Creating from .env.example..."
        cp .env.example .env
        print_warning "Please configure your .env file with API keys!"
    else
        print_error "No .env or .env.example file found in backend/"
    fi
else
    print_status ".env file found"
fi

# Check if port is available
if ! check_port $BACKEND_PORT; then
    print_warning "Port $BACKEND_PORT is already in use"
    kill_port $BACKEND_PORT
fi

# Start backend
print_info "Starting FastAPI backend on port $BACKEND_PORT..."
uvicorn main:app --reload --host 0.0.0.0 --port $BACKEND_PORT > backend.log 2>&1 &
BACKEND_PID=$!

# Wait for backend to start
wait_for_service $BACKEND_PORT "Backend"

echo ""
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}                    Setting up Frontend                       ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""

cd ../frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    print_info "Installing frontend dependencies..."
    npm install >/dev/null 2>&1
    print_status "Frontend dependencies installed"
else
    print_status "Frontend dependencies already installed"
fi

# Check for .env file
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        print_warning "No .env file found. Creating from .env.example..."
        cp .env.example .env
        
        # Update .env with correct backend URL
        if [[ "$OSTYPE" == "darwin"* ]]; then
            sed -i '' "s|VITE_API_URL=.*|VITE_API_URL=http://localhost:$BACKEND_PORT|" .env
            sed -i '' "s|VITE_WS_URL=.*|VITE_WS_URL=ws://localhost:$BACKEND_PORT|" .env
        else
            sed -i "s|VITE_API_URL=.*|VITE_API_URL=http://localhost:$BACKEND_PORT|" .env
            sed -i "s|VITE_WS_URL=.*|VITE_WS_URL=ws://localhost:$BACKEND_PORT|" .env
        fi
        
        print_warning "Please add your Clerk publishable key to frontend/.env!"
    else
        print_error "No .env or .env.example file found in frontend/"
    fi
else
    print_status ".env file found"
fi

# Check if port is available
if ! check_port $FRONTEND_PORT; then
    print_warning "Port $FRONTEND_PORT is already in use"
    kill_port $FRONTEND_PORT
fi

# Start frontend
print_info "Starting Vite frontend on port $FRONTEND_PORT..."
npm run dev -- --port $FRONTEND_PORT --host 0.0.0.0 > frontend.log 2>&1 &
FRONTEND_PID=$!

# Wait for frontend to start
wait_for_service $FRONTEND_PORT "Frontend"

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}           Claude Chat App Successfully Started!              ${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""
print_status "Frontend: ${GREEN}http://localhost:$FRONTEND_PORT${NC}"
print_status "Backend API: ${GREEN}http://localhost:$BACKEND_PORT${NC}"
print_status "Backend Docs: ${GREEN}http://localhost:$BACKEND_PORT/docs${NC}"

if [ "$DOCKER_STARTED" = true ]; then
    echo ""
    print_info "Docker Services:"
    print_status "Redis: localhost:$REDIS_PORT"
    print_status "Elasticsearch: http://localhost:$ELASTICSEARCH_PORT"
    print_status "Kibana: http://localhost:5601"
    print_status "Weaviate: http://localhost:$WEAVIATE_PORT"
fi

echo ""
print_info "Logs:"
print_status "Backend: backend/backend.log"
print_status "Frontend: frontend/frontend.log"

echo ""
if [ -f "backend/.env" ]; then
    # Check if API keys are configured
    if grep -q "your_" backend/.env 2>/dev/null; then
        print_warning "Don't forget to configure your API keys in backend/.env!"
    fi
fi

if [ -f "frontend/.env" ]; then
    if grep -q "your_clerk" frontend/.env 2>/dev/null; then
        print_warning "Don't forget to add your Clerk key in frontend/.env!"
    fi
fi

echo ""
print_info "Press ${RED}CTRL+C${NC} to stop all services"
echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"

# Keep script running
while true; do
    # Check if backend is still running
    if ! kill -0 $BACKEND_PID 2>/dev/null; then
        print_error "Backend crashed! Check backend/backend.log for details"
        cleanup
    fi
    
    # Check if frontend is still running
    if ! kill -0 $FRONTEND_PID 2>/dev/null; then
        print_error "Frontend crashed! Check frontend/frontend.log for details"
        cleanup
    fi
    
    sleep 5
done