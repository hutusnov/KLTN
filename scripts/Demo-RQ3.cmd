@echo off
setlocal
cd /d "%~dp0"
if not defined NPG_PYTHON if not exist ".venv\Scripts\python.exe" if exist "..\NetPolGuard-Demo\.venv\Scripts\python.exe" set "NPG_PYTHON=%CD%\..\NetPolGuard-Demo\.venv\Scripts\python.exe"
call Demo.cmd --case rollback
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
