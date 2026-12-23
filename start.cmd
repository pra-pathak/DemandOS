@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 goto pip
uv sync --locked --no-dev || goto failed
goto serve
:pip
if not exist ".venv\Scripts\python.exe" python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
:serve
echo Open http://127.0.0.1:8061 after startup. Press Ctrl+C to stop.
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8061 --no-access-log
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or startup failed. See README.md for troubleshooting.
pause
exit /b 1
