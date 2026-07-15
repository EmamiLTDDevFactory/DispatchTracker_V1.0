#!/bin/bash
# EMAMI DISPATCH INTELLIGENCE SYSTEM
# Usage: chmod +x start.sh && ./start.sh

set -e
[ -f .env ] && export $(grep -v '^#' .env | xargs) && echo "[env] Loaded .env"

export APP_PORT="${APP_PORT:-8500}"

# Kill any previous instance on the same port
echo "[start] Clearing port $APP_PORT…"
lsof -ti:$APP_PORT | xargs kill -9 2>/dev/null || true
sleep 1

echo "[app] Starting DIS Gateway on port $APP_PORT…"
streamlit run streamlit_app/app.py \
    --server.port $APP_PORT \
    --server.headless true \
    --theme.base dark &
APP_PID=$!

echo ""
echo "══════════════════════════════════════════════════════"
echo "  EMAMI DISPATCH INTELLIGENCE SYSTEM"
echo "══════════════════════════════════════════════════════"
echo "  DIS Gateway  →  http://localhost:$APP_PORT"
echo "══════════════════════════════════════════════════════"
echo ""
echo "  From gateway:  Depot Login  OR  Admin Login"
echo "══════════════════════════════════════════════════════"
echo ""
echo "Press Ctrl+C to stop."

trap "kill $APP_PID 2>/dev/null; exit 0" SIGINT SIGTERM
wait