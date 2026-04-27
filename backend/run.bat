@echo off
echo ========================================
echo   Pixel Art Backend Server
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] Checking Python version...
python --version
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    pause
    exit /b 1
)

echo.
echo [2/3] Installing/Upgrading dependencies...
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo [3/3] Starting server...
echo.
echo Server will be running at:
echo   - HTTP: http://localhost:5000
echo   - WebSocket: ws://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

python app.py

echo.
echo Server stopped.
pause
