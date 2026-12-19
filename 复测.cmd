@echo off
setlocal
cd /d "%~dp0"
if not defined APP_PY if exist ".venv\Scripts\python.exe" set "APP_PY=%CD%\.venv\Scripts\python.exe"
node test09.cjs
if errorlevel 1 pause
