@echo off
echo ========================================
echo   RESTAURANDO VERSION BASELINE
echo ========================================
echo.

echo [1/3] Restaurando codigo Arduino...
copy "backup_baseline\main_baseline.cpp" "src\main.cpp" /Y
if %errorlevel% neq 0 (
    echo ERROR: No se pudo restaurar main.cpp
    pause
    exit /b 1
)

echo [2/3] Restaurando interfaz Python...
copy "backup_baseline\interface_baseline.py" "python\interface.py" /Y
if %errorlevel% neq 0 (
    echo ERROR: No se pudo restaurar interface.py
    pause
    exit /b 1
)

echo [3/3] Restaurando configuracion PlatformIO...
copy "backup_baseline\platformio_baseline.ini" "platformio.ini" /Y
if %errorlevel% neq 0 (
    echo ERROR: No se pudo restaurar platformio.ini
    pause
    exit /b 1
)

echo.
echo ========================================
echo   RESTAURACION COMPLETADA CON EXITO
echo ========================================
echo.
echo La version baseline ha sido restaurada.
echo Puedes compilar y subir el codigo al Arduino.
echo.
pause
