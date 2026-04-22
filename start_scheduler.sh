#!/bin/bash
# 启动定时任务

cd "$(dirname "$0")"

echo "Starting Market Agent Scheduler..."
python -c "
from scheduler.tasks import scheduler
scheduler.start()
"
