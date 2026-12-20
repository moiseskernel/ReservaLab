@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  echo Execute Instalar_ReservaLab.bat primeiro.
  goto falha
)
".venv\Scripts\python.exe" ambiente.py encerrar
if errorlevel 1 goto falha
exit /b 0
:falha
if not defined RESERVALAB_AUTOMATICO pause
exit /b 1
