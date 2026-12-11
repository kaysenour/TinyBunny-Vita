@echo off
rem Creates dist\TinyBunnyVitaConverter, which runs without installing Python.
setlocal
cd /d "%~dp0"

if not exist "venv\ready.txt" (
  echo Run Convert.bat once first.
  pause
  exit /b 1
)

venv\Scripts\python.exe -m pip install --disable-pip-version-check pyinstaller
if errorlevel 1 goto failed
venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onedir --name TinyBunnyVitaConverter --paths unrpyc --hidden-import unrpyc --hidden-import deobfuscate --collect-submodules decompiler --collect-data imageio_ffmpeg --collect-binaries imageio_ffmpeg --add-data "tbvita\engine_files.txt;tbvita" converter.py
if errorlevel 1 goto failed
copy /y README.md dist\TinyBunnyVitaConverter\ >nul
copy /y unrpyc\LICENSE dist\TinyBunnyVitaConverter\unrpyc-LICENSE.txt >nul
echo.
echo Done: dist\TinyBunnyVitaConverter
pause
exit /b 0

:failed
echo Failed. See the messages above.
pause
exit /b 1
