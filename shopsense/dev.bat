@echo off
REM ---------------------------------------------------------------------
REM  ShopSense Analytics - development mode
REM  Opens two windows: the API with hot reload, and Vite with hot reload.
REM  Use run.bat for normal use; this file is for changing the code.
REM ---------------------------------------------------------------------
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] The virtual environment does not exist yet.
    echo         Run run.bat once to set everything up.
    pause
    exit /b 1
)

echo Starting the backend on http://127.0.0.1:8000 ...
start "ShopSense API" cmd /k ".venv\Scripts\python.exe -m uvicorn main:app --reload --app-dir backend --host 127.0.0.1 --port 8000"

echo Starting the frontend on http://127.0.0.1:5173 ...
start "ShopSense UI" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"

echo.
echo Both windows are starting. Open http://127.0.0.1:5173 in your browser.
echo Close the two windows to stop.
endlocal
