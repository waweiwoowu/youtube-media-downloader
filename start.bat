@echo off
REM Starts the app without a console window: pythonw runs the launcher, which supervises the
REM GUI and applies engine updates between runs. Its output goes to
REM %LOCALAPPDATA%\ytmd\logs\ytmd.log. All logic lives in Python (ytmd.launcher).
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo The app is not installed yet. Double-click install.bat first.
    pause
    exit /b 1
)
REM Activating puts the environment's Scripts folder, where Deno is, on PATH.
call .venv\Scripts\activate.bat
start "" ".venv\Scripts\pythonw.exe" -m ytmd.launcher
