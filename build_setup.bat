@echo off
cd /d "%~dp0"
echo Building LCM_PCM_Clicker.exe...
python -m PyInstaller --noconfirm --onefile --windowed --name LCM_PCM_Clicker --hidden-import=pynput.keyboard._win32 --hidden-import=pynput.mouse._win32 clicker.py
if errorlevel 1 goto :fail
copy /Y dist\LCM_PCM_Clicker.exe . >nul

echo Building LCM_PCM_Clicker_Setup.exe...
python -m PyInstaller --noconfirm --onefile --windowed --name LCM_PCM_Clicker_Setup --add-data "LCM_PCM_Clicker.exe;." installer.py
if errorlevel 1 goto :fail
copy /Y dist\LCM_PCM_Clicker_Setup.exe . >nul

echo.
echo Done:
echo   LCM_PCM_Clicker.exe
echo   LCM_PCM_Clicker_Setup.exe
pause
exit /b 0

:fail
echo Build failed.
pause
exit /b 1
