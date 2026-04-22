#!/bin/bash

cd "$(dirname "$0")"

export MARKET_AGENT_ROOT="$(pwd)"

LOG_FILE="logs/streamlit.log"
mkdir -p logs

echo "Starting Market Agent Web UI..."
echo "Log file: $LOG_FILE"

nohup ~/.local/bin/streamlit run app.py --server.port 8501 --server.headless true > "$LOG_FILE" 2>&1 &

PID=$!
echo "Streamlit started with PID: $PID"
echo $PID > logs/streamlit.pid

sleep 2

if ps -p $PID > /dev/null; then
    echo "Market Agent Web UI is running on http://localhost:8501"
else
    echo "Failed to start Streamlit"
    exit 1
fi
