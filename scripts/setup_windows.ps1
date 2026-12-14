# TEDDY Automated Windows Setup Script
param(
    [switch]$SkipModelCheck
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RootDir

Write-Host "=== TEDDY Windows Setup ===" -ForegroundColor Cyan

# 1. Diagnostics
& "$RootDir\scripts\diagnostics.ps1"

# 2. Python Virtual Environment
if (-not (Test-Path "$RootDir\.venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment (.venv)..." -ForegroundColor Cyan
    python -m venv "$RootDir\.venv"
} else {
    Write-Host "[OK] .venv already exists." -ForegroundColor Green
}

Write-Host "Installing Python backend dependencies..." -ForegroundColor Cyan
& "$RootDir\.venv\Scripts\pip.exe" install -r "$RootDir\requirements.txt"

# 3. Frontend Dependencies
if (Test-Path "$RootDir\frontend\package.json") {
    Write-Host "Installing Frontend dependencies..." -ForegroundColor Cyan
    Push-Location "$RootDir\frontend"
    npm.cmd install
    Pop-Location
}

# 4. Application Directories
New-Item -ItemType Directory -Force -Path "$RootDir\TEDDY_Projects" | Out-Null
if (-not (Test-Path "$RootDir\.env")) {
    Copy-Item "$RootDir\.env.example" "$RootDir\.env"
}

# 5. Check Ollama models
if (-not $SkipModelCheck) {
    $ollama = Get-Command ollama -ErrorAction SilentlyContinue
    if ($ollama) {
        Write-Host "Checking local Ollama models..." -ForegroundColor Cyan
        ollama list
    } else {
        Write-Host "[WARN] Ollama not found. Install from https://ollama.com/download" -ForegroundColor Yellow
    }
}

Write-Host "=== Setup Complete ===" -ForegroundColor Green
