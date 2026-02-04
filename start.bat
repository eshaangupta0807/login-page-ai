@echo off
echo ========================================
echo    AI Interview Intelligence Platform
echo ========================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    exit /b 1
)

:: Create virtual environment if it doesn't exist
if not exist "backend\venv" (
    echo Creating virtual environment...
    cd backend
    python -m venv venv
    cd ..
)

:: Activate and install dependencies
echo Installing backend dependencies...
cd backend
call venv\Scripts\activate
pip install -r requirements.txt -q

:: Create .env if it doesn't exist
if not exist ".env" (
    copy .env.example .env
    echo.
    echo NOTE: Created .env file. Add your OPENAI_API_KEY for AI features.
    echo       The app will work with mock data without the key.
    echo.
)

:: Start backend
echo.
echo Starting backend server on http://localhost:8000
echo API docs available at http://localhost:8000/docs
echo.
start cmd /k "venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

:: Go back and start frontend
cd ..
echo Starting frontend server on http://localhost:3000
echo.
cd frontend
start cmd /k "python -m http.server 3000"

echo.
echo ========================================
echo Both servers are starting...
echo.
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo ========================================
echo.
echo Press any key to exit...
pause >nul
