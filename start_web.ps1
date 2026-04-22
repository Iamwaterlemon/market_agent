# 启动Web界面

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "Starting Market Agent Web UI..."
streamlit run app.py --server.port 8501