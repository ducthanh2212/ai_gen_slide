@echo off
echo 🚀 Starting Auto Slide Generator API...

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed. Please install Python 3.10 or higher.
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📚 Installing dependencies...
pip install -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo ⚠️  .env file not found. Copying from .env.example...
    copy .env.example .env
    echo 📝 Please edit .env file with your API keys before running again.
    echo    The application will work with fallback content if no API keys are provided.
)

REM Create necessary directories
echo 📁 Creating necessary directories...
if not exist "slides" mkdir slides
if not exist "temp" mkdir temp

REM Start the server
echo 🌟 Starting FastAPI server...
echo 📖 API Documentation will be available at: http://localhost:8000/docs
echo 🏥 Health check available at: http://localhost:8000/health
echo ⏹️  Press Ctrl+C to stop the server
echo.

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
