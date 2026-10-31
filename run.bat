@echo off
rem Start MiniDash for quick manual testing, and open the page in the browser.
rem   run.bat          keep the existing database (minidash.db)
rem   run.bat fresh    delete it first: 5 restaurants, no orders, next order is #1
rem Stop the server with Ctrl+C. Python code changes reload by themselves; for
rem src\static\index.html changes, press F5 in the browser.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo .venv not found. Set it up first, as in the README:
    echo   python -m venv .venv
    echo   .venv\Scripts\python -m pip install -r requirements.txt
    exit /b 1
)
set "MINIDASH_DB=minidash.db"
if /i "%~1"=="fresh" (
    if exist "%MINIDASH_DB%" del "%MINIDASH_DB%"
    echo Starting with an empty database: 5 restaurants, no orders.
)
rem Open the page after a short wait, so the server is up when the browser asks.
start "" /b powershell -NoProfile -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:8000/'"
.venv\Scripts\python -m uvicorn src.main:app --reload
endlocal
