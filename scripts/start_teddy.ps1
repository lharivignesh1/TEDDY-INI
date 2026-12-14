# TEDDY Unified Launcher (Backend + Frontend)
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RootDir

$PythonExe = "$RootDir\.venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Host "[ERROR] Virtual environment not found. Run .\scripts\setup_windows.ps1 first." -ForegroundColor Red
    exit 1
}

# Ensure Ollama is running if installed
$ollamaCmd = Get-Command ollama -ErrorAction SilentlyContinue
if ($ollamaCmd) {
    try {
        Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null
    } catch {
        Write-Host "Starting local Ollama service..." -ForegroundColor Cyan
        Start-Process -FilePath $ollamaCmd.Source -ArgumentList "serve" -WindowStyle Hidden
        Start-Sleep -Seconds 2
    }
}

# Check if backend is already running
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8420/api/health" -TimeoutSec 2
    Write-Host "[OK] TEDDY Backend is already running." -ForegroundColor Green
    $BackendProc = $null
} catch {
    Write-Host "Starting TEDDY Python Backend on http://127.0.0.1:8420 ..." -ForegroundColor Cyan
    $BackendProc = Start-Process -FilePath $PythonExe -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8420" -PassThru -WindowStyle Minimized

    $ready = $false
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 500
        try {
            $h = Invoke-RestMethod -Uri "http://127.0.0.1:8420/api/health" -TimeoutSec 2
            if ($h.status -eq "ok") { $ready = $true; break }
        } catch {}
    }
    if (-not $ready) {
        Write-Host "[ERROR] Backend failed to start within 10s." -ForegroundColor Red
        if ($BackendProc) { Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue }
        exit 1
    }
    Write-Host "[OK] Backend healthy." -ForegroundColor Green
}

try {
    $TauriExe = "$RootDir\frontend\src-tauri\target\release\teddy.exe"
    if (Test-Path $TauriExe) {
        Write-Host "Launching TEDDY Desktop..." -ForegroundColor Cyan
        & $TauriExe
    } else {
        Write-Host "Starting TEDDY Frontend (Vite) on http://localhost:5173 ..." -ForegroundColor Cyan
        Push-Location "$RootDir\frontend"
        Start-Process "http://localhost:5173"
        npm.cmd run dev
        Pop-Location
    }
} finally {
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Write-Host "Stopping TEDDY Backend..." -ForegroundColor Cyan
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
