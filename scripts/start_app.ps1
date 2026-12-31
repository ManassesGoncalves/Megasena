# Script de inicializacao do Mega Analytics no Windows (Backend FastAPI + Frontend Vite)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$FrontendDir = Join-Path $Root "frontend"

if (-not (Test-Path $Python)) {
    throw "Ambiente virtual nao encontrado em `.venv`. Execute: py -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
}

Write-Host "Iniciando Mega Analytics API (http://127.0.0.1:8000)..." -ForegroundColor Green
$env:PYTHONPATH = Join-Path $Root "src"
$ApiProc = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "mega_analytics.api:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $Root -PassThru

$ApiReady = $false
for ($i = 0; $i -lt 60; $i++) {
    try {
        $Health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2
        if ($Health.status -eq "ok") {
            $ApiReady = $true
            break
        }
    } catch {
        Start-Sleep -Milliseconds 500
    }
}

if (-not $ApiReady) {
    Stop-Process -Id $ApiProc.Id -Force -ErrorAction SilentlyContinue
    throw "A API nao ficou pronta em 30 segundos. Verifique os logs do processo em outra janela."
}

Write-Host "Iniciando Frontend React + Plotly (http://localhost:5173)..." -ForegroundColor Cyan
$WebProc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm run dev:frontend" -WorkingDirectory $FrontendDir -PassThru

Write-Host ""
Write-Host "Mega Analytics ativo!" -ForegroundColor Green
Write-Host "  Dashboard: http://localhost:5173"
Write-Host "  API Docs:  http://127.0.0.1:8000/docs"
Write-Host "Pressione ENTER para encerrar ambos os servidores."
[void][System.Console]::ReadLine()

Stop-Process -Id $WebProc.Id -Force -ErrorAction SilentlyContinue
Stop-Process -Id $ApiProc.Id -Force -ErrorAction SilentlyContinue
