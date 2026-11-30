@echo off
setlocal
cd /d "%~dp0"
title Odhikar News Auto Publisher - Windows Installer Build

echo Building the Windows desktop app...
python -m pip install --upgrade pip
if errorlevel 1 goto :fail
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail
python -m playwright install chromium
if errorlevel 1 goto :fail
python -m unittest tests.test_core tests.test_pipeline tests.test_gui_smoke -v
if errorlevel 1 goto :fail
python -m PyInstaller --noconfirm packaging\odhikar.spec
if errorlevel 1 goto :fail

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Inno Setup 6 is required to create the installer.
  echo Download it from https://jrsoftware.org/isinfo.php and run this file again.
  goto :fail
)
"%ISCC%" packaging\installer.iss
if errorlevel 1 goto :fail

echo.
echo SUCCESS: dist\OdhikarNewsAutoPublisher_Setup.exe
echo Right-click the installed app on the Taskbar and choose Pin to taskbar.
pause
exit /b 0

:fail
echo.
echo BUILD FAILED. Copy the error text above and send it for troubleshooting.
pause
exit /b 1
