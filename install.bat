@echo off
cd /d "%~dp0"
echo YouTube Media Downloader - Installation Script
echo ==============================================

REM Python 3.11 or newer. Checked before anything else, so a too-old Python never removes a
REM working environment. A missing python also fails here.
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 (
    echo This app needs Python 3.11 or newer. Install it ^(see README^), then run install.bat again.
    pause
    exit /b 1
)

REM Check if virtual environment already exists
if exist ".venv" (
    echo Virtual environment already exists.
    REM choice sets ERRORLEVEL, which is read when each line runs. A variable set by set /p
    REM inside this block would be read before the question was asked.
    choice /c YN /m "Recreate it"
    if errorlevel 2 (
        echo Installation cancelled.
        pause
        exit /b 0
    )
    echo Removing existing virtual environment...
    rmdir /s /q .venv
)

echo.
echo Creating virtual environment...
python -m venv .venv

if errorlevel 1 (
    echo Error: Failed to create virtual environment.
    pause
    exit /b 1
)

echo.
echo Activating virtual environment...
call .venv\Scripts\activate.bat

if errorlevel 1 (
    echo Error: Failed to activate virtual environment.
    pause
    exit /b 1
)

echo.
echo Installing the app and its dependencies...
python -m pip install -e .

if errorlevel 1 (
    echo Error: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Checking for ffmpeg...
python scripts\fetch_ffmpeg.py

if errorlevel 1 (
    echo Warning: the ffmpeg step failed. The app will start, and will say how to add ffmpeg.
)

echo.
echo Done. Start the app with run_gui.bat.
echo.

pause
