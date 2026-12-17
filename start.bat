@echo off
setlocal
cd /d "%~dp0" || goto fail
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto fail
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import pygame; assert pygame.version.vernum >= (2, 5, 0)" >nul 2>&1
if errorlevel 1 (
    "%PY%" -m pip install -r requirements.txt || goto fail
)
"%PY%" main.py || goto fail
exit /b 0

:fail
echo Failed to start the game. Check Python and the error above.
pause
exit /b 1
