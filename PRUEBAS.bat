@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Primero ejecuta INICIAR.bat para preparar el entorno.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py test -v 1
if errorlevel 1 goto error
echo Todas las pruebas se completaron correctamente.
pause
exit /b 0
:error
echo La comprobacion detecto un problema.
pause
exit /b 1
