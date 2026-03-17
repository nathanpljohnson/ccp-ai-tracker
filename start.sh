#!/bin/sh
# Start CCP AI Tracker (backend + frontend)
# Usage: ./start.sh
#
# Backend: http://localhost:8000
# Frontend: http://localhost:5173

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Backend
echo "Starting backend..."
cd "$SCRIPT_DIR/backend"
DB_PATH="$SCRIPT_DIR/backend/data/db.sqlite" \
  python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Frontend
echo "Starting frontend..."
cd "$SCRIPT_DIR/frontend"
npm run dev -- --port 5173 &
FRONTEND_PID=$!

echo ""
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop both servers."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
