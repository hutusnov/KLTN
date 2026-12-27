@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
if not defined NPG_PYTHON if exist ".venv\Scripts\python.exe" set "NPG_PYTHON=%CD%\.venv\Scripts\python.exe"
if not defined NPG_PYTHON if exist "..\NetPolGuard-Demo\.venv\Scripts\python.exe" set "NPG_PYTHON=%CD%\..\NetPolGuard-Demo\.venv\Scripts\python.exe"
if not defined NPG_PYTHON set "NPG_PYTHON=python"
"%NPG_PYTHON%" -m scripts.demo_e3
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
