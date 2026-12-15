@echo off
setlocal
cd /d "%~dp0"
if not exist "src\netpolguard" (
    echo Use the packaged demo folder. See docs/demo-thesis.md.
    exit /b 2
)
set "PYTHONPATH=%CD%\src"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
if not defined NPG_PYTHON set "NPG_PYTHON=python"
if exist ".venv\Scripts\python.exe" if "%NPG_PYTHON%"=="python" set "NPG_PYTHON=.venv\Scripts\python.exe"
if "%~1"=="" (
    "%NPG_PYTHON%" -m scripts.demo_thesis --case both --pause
    if errorlevel 1 (
        pause
        exit /b 1
    )
    pause
) else (
    "%NPG_PYTHON%" -m scripts.demo_thesis %*
)
