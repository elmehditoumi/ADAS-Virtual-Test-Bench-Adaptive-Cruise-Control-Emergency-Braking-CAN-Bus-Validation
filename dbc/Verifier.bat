@echo off
cd /d "%~dp0"
if not exist ".dbcenv\Scripts\python.exe" (
 where py >nul 2>nul
 if errorlevel 1 (python -m venv .dbcenv) else (py -3 -m venv .dbcenv)
)
set "P=.dbcenv\Scripts\python.exe"
"%P%" -c "import cantools" 2>nul
if errorlevel 1 "%P%" -m pip install cantools
if errorlevel 1 goto fin
if "%~1"=="" ("%P%" verifier.py) else ("%P%" verifier.py "%~1")
:fin
pause
