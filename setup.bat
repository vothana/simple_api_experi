@echo off
echo Setting up API Pentesting Tool...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    exit /b 1
)

REM Remove existing virtual environment if it exists (to fix corrupted venv)
if exist .venv (
    echo Removing existing virtual environment...
    rmdir /s /q .venv
    if errorlevel 1 (
        echo Warning: Could not remove existing .venv folder. Please delete it manually and try again.
        exit /b 1
    )
)

REM Create virtual environment
echo Creating virtual environment...
python -m venv .venv
if errorlevel 1 (
    echo Error: Failed to create virtual environment
    exit /b 1
)

REM Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Upgrade pip using python -m pip to ensure we use the correct Python
echo Upgrading pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo Error: Failed to upgrade pip
    exit /b 1
)

REM Install dependencies using python -m pip to ensure we use the correct Python
echo Installing dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    exit /b 1
)

echo.
echo Setup complete!
echo.
echo To activate the virtual environment in the future, run:
echo   .venv\Scripts\activate
echo.
echo To run the application:
echo   python main.py
echo.

pause

