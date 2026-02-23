#!/bin/bash

# MedGuard - Comprehensive Service Startup Script
# This script automatically starts all required services for MedGuard

set -e  # Exit on error

echo "🚀 Starting MedGuard Services..."
echo "================================"

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if a port is in use
port_in_use() {
    lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1
}

# 1. Check Python virtual environment
echo ""
echo "📦 Checking Virtual Environment..."
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating one...${NC}"
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi

# Activate virtual environment
source venv/bin/activate
echo -e "${GREEN}✓ Virtual environment activated${NC}"

# 2. Install/Update Python dependencies
echo ""
echo "📚 Installing Dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -q -r requirements.txt
    echo -e "${GREEN}✓ Python dependencies installed${NC}"
else
    echo -e "${YELLOW}⚠ requirements.txt not found${NC}"
fi

# 3. Check Ollama service
echo ""
echo "🤖 Checking Ollama LLM Service..."
if ! command_exists ollama; then
    echo -e "${RED}✗ Ollama is not installed!${NC}"
    echo "Please install Ollama from: https://ollama.ai"
    exit 1
fi

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠ Ollama is not running. Starting...${NC}"
    ollama serve &
    OLLAMA_PID=$!
    sleep 3
    echo -e "${GREEN}✓ Ollama service started (PID: $OLLAMA_PID)${NC}"
else
    echo -e "${GREEN}✓ Ollama is already running${NC}"
fi

# 4. Check for required model
echo ""
echo "🧠 Checking LLM Model..."
if ollama list | grep -q "deepseek-r1:1.5b"; then
    echo -e "${GREEN}✓ Model deepseek-r1:1.5b is available${NC}"
else
    echo -e "${YELLOW}⚠ Model deepseek-r1:1.5b not found${NC}"
    echo "You may need to pull it with: ollama pull deepseek-r1:1.5b"
fi

# 5. Start Backend
echo ""
echo "🔧 Starting Backend (FastAPI)..."
if port_in_use 8000; then
    echo -e "${YELLOW}⚠ Port 8000 is already in use${NC}"
    echo "Backend may already be running"
else
    cd backend
    uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!
    cd ..
    sleep 2
    
    # Health check
    if curl -s http://localhost:8000/ >/dev/null 2>&1; then
        echo -e "${GREEN}✓ Backend started successfully (PID: $BACKEND_PID)${NC}"
    else
        echo -e "${RED}✗ Backend failed to start${NC}"
    fi
fi

# 6. Start Frontend (if exists)
if [ -d "frontend" ]; then
    echo ""
    echo "🎨 Starting Frontend..."
    if port_in_use 5173; then
        echo -e "${YELLOW}⚠ Port 5173 is already in use${NC}"
        echo "Frontend may already be running"
    else
        cd frontend
        if [ -f "package.json" ]; then
            # Install npm dependencies if node_modules doesn't exist
            if [ ! -d "node_modules" ]; then
                echo "Installing frontend dependencies..."
                npm install
            fi
            npm run dev &
            FRONTEND_PID=$!
            cd ..
            sleep 2
            echo -e "${GREEN}✓ Frontend started (PID: $FRONTEND_PID)${NC}"
        else
            echo -e "${YELLOW}⚠ package.json not found in frontend${NC}"
            cd ..
        fi
    fi
fi

# 7. Display status
echo ""
echo "================================"
echo -e "${GREEN}✅ MedGuard is running!${NC}"
echo "================================"
echo ""
echo "📍 Service URLs:"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
if [ -d "frontend" ]; then
    echo "   Frontend: http://localhost:5173"
fi
echo "   Ollama:   http://localhost:11434"
echo ""
echo "Press Ctrl+C to stop all services."
echo ""

# Trap to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping MedGuard services..."
    [ ! -z "$BACKEND_PID" ] && kill $BACKEND_PID 2>/dev/null && echo "✓ Backend stopped"
    [ ! -z "$FRONTEND_PID" ] && kill $FRONTEND_PID 2>/dev/null && echo "✓ Frontend stopped"
    [ ! -z "$OLLAMA_PID" ] && kill $OLLAMA_PID 2>/dev/null && echo "✓ Ollama stopped"
    exit 0
}

trap cleanup INT TERM

# Wait for all background processes
wait
