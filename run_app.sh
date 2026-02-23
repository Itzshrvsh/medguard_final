#!/bin/bash

# MedGuard Simplified Startup Script
# For full service management, use: ./start_services.sh

echo "🚀 Starting MedGuard..."

# Check Ollama connectivity
if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    echo "⚠️  Ollama is not running. Please start Ollama first."
    echo "   Run: ollama serve"
    exit 1
fi

# Start Backend
echo "Starting Backend..."
cd backend
source ../venv/bin/activate  # Use parent-level venv
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

# Start Frontend (if exists)
if [ -d "frontend" ]; then
    echo "Starting Frontend..."
    cd frontend
    npm run dev &
    FRONTEND_PID=$!
    cd ..
fi

echo ""
echo "✅ MedGuard is running!"
echo "   Backend:  http://localhost:8000"
echo "   Frontend: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop."

# Trap Ctrl+C to kill both processes
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" INT
wait

