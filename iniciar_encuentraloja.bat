@echo off
title EncuentraLoja - Servidor Web
cd /d "%~dp0"
echo ======================================================
echo   Iniciando EncuentraLoja en http://127.0.0.1:8085/
echo   No cierres esta ventana mientras uses la aplicacion.
echo ======================================================
start /b cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8085/"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8085 --noreload
pause
