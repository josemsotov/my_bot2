@echo off
echo Intentando reiniciar servicios USB...
net stop usbhub /y
net start usbhub
timeout /t 3 /nobreak
echo Intentando cargar firmware...
cd /d "C:\Users\Laptop\Desktop\motor_interface_v2\motor_interface_v4"
C:\Users\Laptop\.platformio\penv\Scripts\platformio.exe run -e uno --target upload
pause
