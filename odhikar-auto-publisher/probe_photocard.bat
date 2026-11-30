@echo off
setlocal
title Odhikar News - Diagnostic (one click)
cd /d "%~dp0"
echo ==============================================================
echo  Odhikar News Auto Publisher - one-click diagnostic
echo  This checks your setup, installs anything missing, then
echo  opens the latest article and records how the photocard works.
echo ==============================================================
echo.

rem --- 1. Find Python ---------------------------------------------------
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo [!] Python is not installed.
  echo     Opening the official Python download page. During install, tick
  echo     "Add python.exe to PATH", then run this file again.
  start "" https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
echo [OK] Python found: %PY%

rem --- 2. Install missing Python packages -------------------------------
%PY% -c "import playwright, bs4, PIL, customtkinter" >nul 2>nul
if errorlevel 1 (
  echo [..] Installing required Python packages - first run only, a few minutes...
  %PY% -m pip install --upgrade pip >nul 2>nul
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 goto :fail
) else (
  echo [OK] Python packages already installed.
)

rem --- 3. Install Playwright's Chromium (idempotent) --------------------
echo [..] Checking Chromium browser for automation...
%PY% -m playwright install chromium
if errorlevel 1 goto :fail
echo [OK] Chromium ready.

rem --- 4. Photocard diagnostic (latest article, no typing needed) ------
echo.
echo [..] Opening the latest Odhikar News article and clicking the photocard button.
echo      A browser window will open - please do not close it until this step finishes.
%PY% tools\probe_photocard.py
if errorlevel 1 goto :fail

rem --- 5. Facebook session check (may ask you to log in once) ----------
echo.
echo [..] Facebook session check. If a login page appears, log in manually in
echo      the browser window (this software never sees your password), then
echo      come back here and press Enter.
%PY% tools\probe_facebook.py
if errorlevel 1 goto :fail

echo.
echo ==============================================================
echo  DONE. Send the newest two JSON files from the "logs" folder
echo  (photocard_probe_*.json and facebook_probe_*.json).
echo ==============================================================
pause
exit /b 0

:fail
echo.
echo [X] A step failed. Copy the messages above and send them to the developer.
pause
exit /b 1
