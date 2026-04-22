#!/bin/bash

cd "$(dirname "$0")"

if [ -f logs/streamlit.pid ]; then
    PID=$(cat logs/streamlit.pid)
    if ps -p $PID > /dev/null 2>&1; then
        kill $PID
        echo "Stopped Streamlit (PID: $PID)"
    else
        echo "Streamlit is not running"
    fi
    rm logs/streamlit.pid
else
    pkill -f "streamlit run app.py" 2>/dev/null
    echo "Stopped Streamlit processes"
fi

echo "Done"
