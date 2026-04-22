# 启动API服务

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "Starting Market Agent API Server..."
python -m uvicorn api.server:app --host 0.0.0.0 --port 8000 --reload