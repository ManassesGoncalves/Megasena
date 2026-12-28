# Script de inicializacao do Mega Analytics no Windows (Backend FastAPI + Frontend Vite)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$FrontendDir = Join-Path $Root "frontend"

Write-Host "Iniciando Mega Analytics API (http://127.0.0.1:8000)..." -ForegroundColor Green
$env:PYTHONPATH = Join-Path $Root "src"
$ApiProc = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "mega_analytics.api:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $Root -PassThru

Start-Sleep -Seconds 2
Write-Host "Iniciando Frontend React + Plotly (http://localhost:5173)..." -ForegroundColor Cyan
$WebProc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm run dev" -WorkingDirectory $FrontendDir -PassThru

Write-Host ""
Write-Host "Mega Analytics ativo!" -ForegroundColor Green
Write-Host "  Dashboard: http://localhost:5173"
Write-Host "  API Docs:  http://127.0.0.1:8000/docs"
Write-Host "Pressione ENTER para encerrar ambos os servidores."
[void][System.Console]::ReadLine()

Stop-Process -Id $WebProc.Id -Force -ErrorAction SilentlyContinue
Stop-Process -Id $ApiProc.Id -Force -ErrorAction SilentlyContinue
