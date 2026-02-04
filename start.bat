@echo off
echo Starting Mustaharak Financial Advisor...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Navigate to backend directory
cd backend

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install requirements
echo Installing requirements...
pip install -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo Creating .env file...
    echo # Gemini API Configuration > .env
    echo GEMINI_API_KEY=your_gemini_api_key_here >> .env
    echo.
    echo Please edit the .env file and add your Gemini API key
    echo You can get your API key from: https://makersuite.google.com/app/apikey
    echo.
)

REM Start the application
echo Starting Mustaharak Financial Advisor...
echo.
echo The application will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
python main.py

pause
