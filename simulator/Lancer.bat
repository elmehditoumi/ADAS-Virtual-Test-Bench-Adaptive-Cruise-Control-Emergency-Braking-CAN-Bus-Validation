@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
if errorlevel 1 goto erreur
:deps
set "P=.venv\Scripts\python.exe"
"%P%" -c "import can,paho.mqtt.client" 2>nul
if errorlevel 1 "%P%" -m pip install python-can==4.6.1 paho-mqtt==2.1.0
if errorlevel 1 goto erreur
"%P%" acc6.py --test > bilan.txt
if errorlevel 1 goto erreur
type bilan.txt | find "PASS"
"%P%" acc6.py
pause
exit /b
:erreur
echo Verifier Python 3.11 ou 3.12, Internet et les messages ci-dessus.
pause
