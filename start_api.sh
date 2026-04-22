#!/bin/bash
# 启动API服务

cd "$(dirname "$0")"

echo "Starting Market Agent API Server..."
python -m uvicorn api.server:app --host 0.0.0.0 --port 8000 --reload
