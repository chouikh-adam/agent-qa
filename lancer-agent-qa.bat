@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Agent QA logiciel - lancement
echo.
echo  ==============================================
echo    Agent QA logiciel - lancement de la demo
echo  ==============================================
echo.
if not exist ".venv\Scripts\python.exe" (
  echo [ERREUR] Environnement .venv introuvable dans %CD%
  pause
  exit /b 1
)
echo [0/5] Arret des anciennes instances (ports 8100 et 8502)...
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r ":8100 :8502" ^| findstr LISTENING') do taskkill /PID %%p /F >nul 2>&1
echo [1/5] Installation du projet en mode editable (version a jour)...
".venv\Scripts\python.exe" -m pip install -e . --quiet --disable-pip-version-check
echo [2/5] Navigateur Chromium pour Playwright...
".venv\Scripts\python.exe" -m playwright install chromium
echo [3/5] Version installee :
".venv\Scripts\agent-qa.exe" version
echo.
echo [4/5] Demarrage de l'API sur http://127.0.0.1:8100 ...
start "Agent QA - API (port 8100)" cmd /k "".venv\Scripts\agent-qa.exe" serve"
timeout /t 8 /nobreak >nul
echo [5/5] Demarrage de l'interface sur http://127.0.0.1:8502 ...
start "Agent QA - Interface (port 8502)" cmd /k "".venv\Scripts\python.exe" -m streamlit run ui\app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true"
timeout /t 12 /nobreak >nul
start "" http://127.0.0.1:8100/docs
start "" http://127.0.0.1:8502
echo.
echo  API (documentation) : http://127.0.0.1:8100/docs
echo  API (sante)         : http://127.0.0.1:8100/health
echo  Interface           : http://127.0.0.1:8502
echo.
echo  Pour arreter : fermez les deux fenetres "Agent QA".
echo.
pause
