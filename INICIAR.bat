@echo off
setlocal
cd /d "%~dp0"
echo.
echo ====================================
echo   SelfPass V3 - Laboratorio Local
echo ====================================
echo.
if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Preparando entorno Python...
  python -m venv .venv
  if errorlevel 1 goto error
)
echo [2/4] Instalando dependencias...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo [3/4] Preparando base de datos...
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto error
echo [4/4] Creando cuentas ficticias...
".venv\Scripts\python.exe" manage.py seed_demo
if errorlevel 1 goto error
echo.
echo Abre en el navegador: http://127.0.0.1:8000/
echo Cuando solicites un codigo, aparecerá aqui en esta consola.
echo Para detener el servidor: Ctrl+C
echo.
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
exit /b 0
:error
echo.
echo Error al preparar SelfPass. Revisa el mensaje anterior.
pause
exit /b 1
