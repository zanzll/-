@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv || goto fail
    ) else (
        py -m venv .venv || goto fail
    )
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import fastapi, uvicorn, sqlalchemy, aiosqlite, alembic, jwt, pwdlib, argon2" >nul 2>&1
if errorlevel 1 "%PY%" -m pip install -r requirements.txt || goto fail
"%PY%" -m alembic upgrade head || goto fail
echo Open http://127.0.0.1:8000 in your browser.
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log || goto fail
exit /b 0
:fail
echo Setup failed. See the error above and README.md.
pause
exit /b 1
