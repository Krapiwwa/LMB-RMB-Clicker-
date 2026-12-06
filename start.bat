@echo off
cd /d "%~dp0"
if exist "%~dp0LCM_PCM_Clicker.exe" (
  start "" "%~dp0LCM_PCM_Clicker.exe"
  exit /b 0
)
if exist "%~dp0dist\LCM_PCM_Clicker.exe" (
  start "" "%~dp0dist\LCM_PCM_Clicker.exe"
  exit /b 0
)
echo EXE не найден. Запускаю через Python...
where python >nul 2>&1
if errorlevel 1 (
  echo Python не найден в PATH.
  pause
  exit /b 1
)
python "%~dp0clicker.py"
if errorlevel 1 pause
