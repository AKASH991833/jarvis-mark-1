@echo off
setlocal
cd /d "%~dp0"
if not exist .markx\Scripts\python.exe call setup_markx.bat
if errorlevel 1 exit /b 1
.markx\Scripts\python.exe markx.py
if errorlevel 1 pause
