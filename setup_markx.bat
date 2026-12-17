@echo off
setlocal
cd /d "%~dp0"
if not exist .markx\Scripts\python.exe (
  where py >nul 2>nul
  if errorlevel 1 (python -m venv .markx) else (py -3 -m venv .markx)
)
if not exist .markx\Scripts\python.exe goto fail
.markx\Scripts\python.exe -m pip install -r requirements-markx.txt || goto fail
.markx\Scripts\python.exe -m playwright install chromium || goto fail
echo Mark X ready. Double-click run_markx.bat
pause
exit /b 0
:fail
echo Installation incomplete. Check Python 3.11, network and the error above.
pause
exit /b 1
