#!/bin/bash

echo "🚀 Starting AI Log Analyzer..."

# Function to check if a port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null ; then
        echo "❌ Port $1 is already in use"
        return 1
    else
        echo "✅ Port $1 is available"
        return 0
    fi
}

# Function to kill processes on a port
kill_port() {
    local port=$1
    local pids=$(lsof -ti :$port 2>/dev/null)
    if [ ! -z "$pids" ]; then
        echo "🔄 Killing existing processes on port $port..."
        echo "$pids" | xargs kill -9 2>/dev/null
        sleep 2
        echo "✅ Port $port cleared"
    fi
}

# Kill any existing processes on required ports
echo "🔍 Checking for existing processes..."

# Kill any existing uvicorn processes
echo "🔄 Checking for existing uvicorn processes..."
pkill -f "uvicorn.*main:app" 2>/dev/null || true

# Kill any existing Next.js processes
echo "🔄 Checking for existing Next.js processes..."
pkill -f "next.*dev" 2>/dev/null || true

# Kill processes on specific ports
kill_port 8000
kill_port 3001

# Check if ports are now available
if ! check_port 8000; then
    echo "❌ Failed to clear port 8000. Please manually stop the service."
    exit 1
fi

if ! check_port 3001; then
    echo "❌ Failed to clear port 3001. Please manually stop the service."
    exit 1
fi

# Start backend
echo "📦 Starting backend..."
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run ./setup.sh first"
    exit 1
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please run ./setup.sh first"
    exit 1
fi

# Start backend in background
source venv/bin/activate
    uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cd ..

# Wait a moment for backend to start
sleep 3

# Start frontend
echo "📦 Starting frontend..."
cd frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "❌ Dependencies not installed. Please run ./setup.sh first"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

# Start frontend in background
    npm run dev -- -p 3001 &
FRONTEND_PID=$!

cd ..

echo ""
echo "🎉 AI Log Analyzer is starting up!"
echo ""
echo "Services:"
echo "  Backend:  http://localhost:8000 (PID: $BACKEND_PID)"
echo "  Frontend: http://localhost:3001 (PID: $FRONTEND_PID)"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    
    # Also kill any processes on our ports
    kill_port 8000
    kill_port 3001
    
    echo "✅ All services stopped"
    exit 0
}

# Set trap to cleanup on script exit
trap cleanup SIGINT SIGTERM

# Wait for user to stop
wait
