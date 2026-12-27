@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
set "PYTHONHOME="
if exist ".venv" (
    echo Existing .venv found. Use a fresh directory.
    exit /b 2
)
python -I -c "import sys,sysconfig;sys.exit(0 if sys.version_info[:2]==(3,12) and sysconfig.get_platform()=='win-amd64' and sys.implementation.name=='cpython' else 2)"
if errorlevel 1 (
    echo CPython 3.12 for Windows x64 required.
    exit /b 2
)
python -I -m venv .venv || exit /b 2
.venv\Scripts\python.exe -I -m pip --isolated install --disable-pip-version-check --no-index --find-links wheels --require-hashes -r requirements.lock || exit /b 2
.venv\Scripts\python.exe -I -m pip check || exit /b 2
set "NPG_PYTHON=.venv\Scripts\python.exe"
call Demo.cmd --case plans || exit /b 2
echo Offline demo verified.
