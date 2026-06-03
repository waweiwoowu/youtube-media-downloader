@echo off
echo YouTube Media Downloader - Build Script
echo ======================================

REM Check if virtual environment exists
if not exist ".venv" (
    echo Error: Virtual environment not found. Please run install.bat first.
    pause
    exit /b 1
)

REM Check if ffmpeg.exe exists
if not exist "ffmpeg.exe" (
    echo Error: ffmpeg.exe not found in project directory.
    echo.
    echo Please download ffmpeg.exe and place it in the project directory:
    echo - From: https://ffmpeg.org/download.html
    echo - Or Windows binaries: https://www.gyan.dev/ffmpeg/builds/
    echo.
    pause
    exit /b 1
)

REM Check if icon file exists
if not exist "youtube_style_icon.ico" (
    echo Warning: youtube_style_icon.ico not found. Build will proceed without icon.
    echo.
)

REM Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

if errorlevel 1 (
    echo Error: Failed to activate virtual environment.
    pause
    exit /b 1
)

REM Install the package (editable) plus the build extra (PyInstaller)
echo.
echo Checking/Installing build dependencies...
pip install -e .[build]

if errorlevel 1 (
    echo Error: Failed to install build dependencies.
    pause
    exit /b 1
)

REM Clean previous build
echo.
echo Cleaning previous build...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist
if exist "YouTubeMediaDownloader.spec" del YouTubeMediaDownloader.spec

REM Build the executable
echo.
echo Building standalone executable...
echo This may take a few minutes...
echo.

pyinstaller --onefile --windowed --paths src --add-binary "ffmpeg.exe;." --add-data "youtube_style_icon.ico;." --icon=youtube_style_icon.ico --name "YouTubeMediaDownloader" scripts\launch_gui.py

if errorlevel 1 (
    echo Error: Build failed.
    pause
    exit /b 1
)

echo.
echo =============================================
echo Build completed successfully!
echo.
echo Your executable is located at:
echo   dist\YouTubeMediaDownloader.exe
echo.
echo You can distribute this single .exe file to others.
echo No Python or ffmpeg installation required for end users.
echo =============================================
echo.

REM Deactivate virtual environment
call deactivate

pause
