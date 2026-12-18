@echo off
setlocal EnableExtensions
title MINDSPACE - One-Click Launcher
color 0B

pushd "%~dp0"
set "ROOT_DIR=%CD%"

echo ================================================================
echo   MINDSPACE - Where Technology Meets Emotional Support
echo   Starting Full-Stack Backend (FastAPI + ML) and Frontend (React)
echo ================================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH. Install Python 3.11+ and retry.
    pause
    exit /b 1
)

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not on PATH. Install Node.js 20+ and retry.
    pause
    exit /b 1
)

if not exist "%ROOT_DIR%\.env" (
    echo [1/6] Creating .env from .env.example...
    copy /Y "%ROOT_DIR%\.env.example" "%ROOT_DIR%\.env" >nul
) else (
    echo [1/6] Found existing .env configuration.
)

echo [2/6] Checking Python backend dependencies...
python -c "import fastapi, uvicorn, sqlalchemy, alembic, sklearn, xgboost, vaderSentiment" >nul 2>&1
if errorlevel 1 (
    echo       Installing Python dependencies from backend\requirements.txt...
    pip install -r "%ROOT_DIR%\backend\requirements.txt"
    if errorlevel 1 (
        echo [ERROR] Failed to install backend Python dependencies.
        pause
        exit /b 1
    )
)

echo [3/6] Checking Frontend Node dependencies...
if not exist "%ROOT_DIR%\frontend\node_modules" (
    echo       Installing npm packages in frontend\...
    pushd "%ROOT_DIR%\frontend"
    call npm.cmd install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
    popd
)

echo [4/6] Running Alembic database migrations...
pushd "%ROOT_DIR%\backend"
python -m alembic upgrade head
if errorlevel 1 (
    echo [WARN] Alembic migration check reported a notice; backend startup will also verify schema.
)
popd

echo [5/6] Clearing any previous MindSpace listeners on ports 8000 and 5173...
powershell -NoProfile -Command "foreach ($p in 8000,5173) { Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { if ($_ -gt 0) { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue } } }" >nul 2>&1

echo [6/6] Launching MindSpace Backend (port 8000) and Frontend (port 5173)...
start "MINDSPACE Backend API (Port 8000)" cmd /k "cd /d ""%ROOT_DIR%\backend"" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
start "MINDSPACE Frontend UI (Port 5173)" cmd /k "cd /d ""%ROOT_DIR%\frontend"" && npm.cmd run dev -- --host 127.0.0.1 --port 5173"

echo.
echo Waiting for Backend & Frontend to become ready (up to 30 seconds)...
powershell -NoProfile -Command "$deadline=(Get-Date).AddSeconds(30); while((Get-Date) -lt $deadline){ try { $b=(Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 'http://127.0.0.1:8000/api/v1/health').StatusCode; $f=(Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 'http://127.0.0.1:5173/').StatusCode; if($b -eq 200 -and $f -eq 200){ exit 0 } } catch {}; Start-Sleep -Seconds 1 }; exit 1"
if errorlevel 1 (
    echo [NOTICE] Servers are still warming up in the two opened terminal windows.
) else (
    echo [READY] Both MindSpace Backend and Frontend are live!
)

echo Opening http://127.0.0.1:5173/ in your default browser...
start "" "http://127.0.0.1:5173/"

echo.
echo ================================================================
echo   MINDSPACE is running!
echo   - Web App : http://127.0.0.1:5173/
echo   - API Docs: http://127.0.0.1:8000/docs
echo   - To stop cleanly later, double-click STOP_MINDSPACE.bat
echo ================================================================
popd
exit /b 0
