# 启动定时任务

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "Starting Market Agent Scheduler..."
python -c "
from scheduler.tasks import scheduler
scheduler.start()
"