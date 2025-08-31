@echo off
echo ========================================
echo   CREANDO BACKUP DE VERSION ACTUAL
echo ========================================
echo.

set /p version_name="Nombre de la version (ej: v2_rampa_suave): "

if "%version_name%"=="" (
    echo Error: Debes especificar un nombre de version
    pause
    exit /b 1
)

set backup_dir=backup_%version_name%_%date:~-4%%date:~-7,2%%date:~-10,2%
mkdir "%backup_dir%" 2>nul

echo [1/3] Copiando codigo Arduino...
copy "src\main.cpp" "%backup_dir%\main_%version_name%.cpp" /Y

echo [2/3] Copiando interfaz Python...
copy "python\interface.py" "%backup_dir%\interface_%version_name%.py" /Y

echo [3/3] Copiando configuracion...
copy "platformio.ini" "%backup_dir%\platformio_%version_name%.ini" /Y

echo.
echo ========================================
echo   BACKUP CREADO: %backup_dir%
echo ========================================
echo.
pause
