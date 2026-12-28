@echo off
setlocal
cd /d "%~dp0"
echo MedTrace - preparing your local workspace
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3 -m venv .venv
if errorlevel 1 goto fallback
goto install
:fallback
python -m venv .venv
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -c "import app" >nul 2>&1
if not errorlevel 1 goto run
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
:run
if not defined MEDTRACE_OPEN set "MEDTRACE_OPEN=1"
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or startup failed. Check the error above and read README.md.
echo Try Python 3.12 if package installation fails. A first install needs internet.
pause
exit /b 1
