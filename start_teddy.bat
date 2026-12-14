@echo off
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\start_teddy.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo TEDDY exited with an error. Press any key to close...
    pause >nul
)
