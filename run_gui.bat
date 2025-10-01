@echo off
echo YouTube Media Downloader - GUI Launcher
echo ======================================

REM Check if virtual environment exists
if not exist ".venv" (
    echo Error: Virtual environment not found. Please run install.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Check if activation was successful
if errorlevel 1 (
    echo Error: Failed to activate virtual environment.
    pause
    exit /b 1
)

REM Run the YouTube GUI application
echo Starting YouTube Media Downloader...
python youtube_gui.py

REM Deactivate virtual environment when done
call deactivate

echo.
echo YouTube Media Downloader has closed.
pause
