@echo off
REM Thin shim — the real build logic lives in scripts\build_exe.py so it can be
REM linted/typed and reused from CI. Run install.bat first to create the venv,
REM and python scripts\fetch_ffmpeg.py to fetch ffmpeg.exe.
echo YouTube Media Downloader - Build
echo ================================

if not exist ".venv" (
    echo Error: Virtual environment not found. Please run install.bat first.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment.
    pause
    exit /b 1
)

python scripts\build_exe.py
set BUILD_RC=%errorlevel%

call deactivate
pause
exit /b %BUILD_RC%
