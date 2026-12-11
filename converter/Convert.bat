@echo off
setlocal
cd /d "%~dp0"
title Tiny Bunny for PS Vita - Data Converter

if exist "venv\ready.txt" goto run

set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && set "PY=python"
if not defined PY goto nopython

echo Preparing the converter. This is only done once, and needs an internet connection...
if exist venv rmdir /s /q venv
%PY% -m venv venv
if errorlevel 1 goto failed
venv\Scripts\python.exe -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
echo ok> "venv\ready.txt"

:run
venv\Scripts\python.exe converter.py %*
if errorlevel 1 pause
exit /b

:nopython
echo Python 3.9 or newer is needed, and was not found.
echo.
echo Install it from https://www.python.org/downloads/
echo Select "Add python.exe to PATH" in the installer, and run this file again.
pause
exit /b 1

:failed
echo.
echo The converter could not be prepared. See the messages above.
pause
exit /b 1
