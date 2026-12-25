@echo off
setlocal
cd /d "%~dp0"
set "PY=%USERPROFILE%\Documents\Codex\2026-12-25\new-chat\work\w3env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -B -c "import streamlit, altair, pandas" >nul 2>&1
if errorlevel 1 (
    echo Please install the dependencies using python -m pip install -r requirements.txt
    pause
    exit /b 1
)
if /i "%~1"=="--check" exit /b 0
"%PY%" -B -m streamlit run app.py --server.address 127.0.0.1 --server.headless false --browser.gatherUsageStats false
if errorlevel 1 pause
