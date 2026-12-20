@echo off
setlocal
cd /d "%~dp0" || exit /b 1
where pnpm.cmd >nul 2>&1 || (echo Instale o pnpm 11 e o Node 24 conforme o README. & goto falha)
if exist ".venv\Scripts\python.exe" goto dependencias
where py >nul 2>&1 || (echo Instale o Python 3.13 com o inicializador py. & goto falha)
py -3.13 -m venv .venv || goto falha
:dependencias
set "PYTHON=.venv\Scripts\python.exe"
if exist ".local\uv\uv-0.14.0.data\scripts\uv.exe" (
  ".local\uv\uv-0.14.0.data\scripts\uv.exe" pip install --python "%PYTHON%" --cache-dir .local/cache -r requirements-testes.txt || goto falha
) else (
  "%PYTHON%" -m pip install -r requirements-testes.txt || goto falha
)
call pnpm.cmd --store-dir .local/pnpm install --frozen-lockfile --ignore-scripts || goto falha
call pnpm.cmd run build || goto falha
"%PYTHON%" ambiente.py instalar || goto falha
echo Instalacao conferida. Use Iniciar_ReservaLab.bat para abrir.
if not defined RESERVALAB_AUTOMATICO pause
exit /b 0
:falha
echo Instalacao interrompida. Verifique a mensagem acima e o README.
if not defined RESERVALAB_AUTOMATICO pause
exit /b 1
