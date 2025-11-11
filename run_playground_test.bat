@echo off
REM Quick start script for testing with LiveKit Playground (Windows)
REM Usage: run_playground_test.bat

echo.
echo ========================================
echo   LiveKit Playground Test - Quick Start
echo ========================================
echo.

REM Check if .env file exists
if not exist ".env" (
    echo [ERROR] .env file not found!
    echo.
    echo Please create a .env file with your API keys.
    echo You can copy .env.example and fill in your keys:
    echo.
    echo   copy .env.example .env
    echo   REM Then edit .env with your actual API keys
    echo.
    pause
    exit /b 1
)

echo [OK] Found .env file

REM Check if venv exists
if not exist "venv" (
    echo [ERROR] Virtual environment not found!
    echo.
    echo Please create a virtual environment first:
    echo   python -m venv venv
    echo.
    pause
    exit /b 1
)

echo [OK] Found virtual environment

REM Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Verify Python version
python --version
echo.

REM Check if required packages are installed
echo Checking dependencies...
python -c "import livekit; import livekit.agents; import livekit_interrupt_handler" 2>nul
if errorlevel 1 (
    echo [ERROR] Required packages not installed!
    echo.
    echo Please install dependencies first:
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

echo [OK] All dependencies installed
echo.
echo ========================================
echo   Starting LiveKit agent...
echo ========================================
echo.
echo Instructions:
echo   1. Wait for 'Agent is ready!' message
echo   2. Open LiveKit Playground: https://cloud.livekit.io/
echo   3. Join the room shown in the logs
echo   4. Test interruptions with fillers (umm, hmm) vs real commands (stop, wait)
echo.
echo Press Ctrl+C to stop the agent
echo.
echo ========================================
echo.

REM Run the agent in production mode (avoids Windows IPC issues)
python test_agent_playground_prod.py start

pause

