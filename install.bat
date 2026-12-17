@echo off
cd /d "%~dp0"
echo YouTube Media Downloader - Installation Script
echo ==============================================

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
    echo Error: Failed to create virtual environment. Please ensure Python is installed.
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
echo Installing Python dependencies...
pip install -e .[dev]

if errorlevel 1 (
    echo Error: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo =============================================
echo Installation completed successfully!
echo.
echo IMPORTANT: You still need to install ffmpeg manually:
echo.
echo 1. Download ffmpeg from: https://ffmpeg.org/download.html
echo 2. Or get Windows binaries from: https://www.gyan.dev/ffmpeg/builds/
echo 3. Add ffmpeg.exe to your system PATH
echo 4. Or place ffmpeg.exe in the project directory for standalone builds
echo.
echo After installing ffmpeg, you can run the application with: run_gui.bat
echo =============================================
echo.

pause
