# 🚀 MOTOR INTERFACE V4 - VERSIÓN BASELINE
**Fecha:** 31 de Agosto, 2025  
**Estado:** ✅ FUNCIONAL Y ESTABLE

## 📋 CARACTERÍSTICAS DE LA VERSIÓN BASELINE

### ✅ **Funcionalidades Implementadas y Probadas:**

#### **🔧 Hardware:**
- **Arduino Uno** con firmware de control diferencial
- **LinkSprite Bluetooth Classic** (no BLE) en pines 4,5
- **Configuración de baudios:** Arduino↔Bluetooth 38400, PC↔Bluetooth 9600 
- **Puerto COM6** funcionando correctamente
- **2 Motores** con drivers ZS-X11H (pines 5-12)

#### **🎮 Controles de Movimiento:**
- **Avanzar+** (▲+): Incrementa PWM +25 y avanza
- **Avanzar-** (▲-): Decrementa PWM -25 y avanza  
- **Giro Izquierdo/Derecho** con velocidad configurable (50-200)
- **Retroceder** con velocidad configurable
- **STOP** con frenado completo
- **Control PWM variable** de 50-255 para avance

#### **📊 Telemetría Funcional:**
- **Valores PWM reales** mostrados en tiempo real (no "RAMPA")
- **HEARTBEAT** cada 1000ms del Arduino
- **Confirmación RECIBIDO** para cada comando
- **Datos DATA,pwm_lh,pwm_rh,0,0** cada 300ms
- **Cálculo de velocidad estimada** basado en PWM

#### **💻 Interfaz Python:**
- **Modo Online/Offline** funcional
- **Conexión directa** a COM6 sin verificación PING
- **Tabla de estado lógico** de pines actualizada en tiempo real
- **Controles de inversión** de dirección por motor
- **Slider de velocidad** para giros y reversa

#### **🔄 Comunicación Bluetooth:**
- **Bidireccional** y estable
- **Formato de comandos:** FORWARD,XXX / LEFT,XXX / RIGHT,XXX / BACKWARD,XXX / STOP
- **Parsing robusto** de telemetría con y sin prefijo "DATA,"
- **Reconexión automática** a múltiples puertos disponibles

## 🛠️ **Archivos de la Versión Baseline:**

### **Arduino (C++):**
- `main_baseline.cpp` - Firmware de control diferencial con PWM variable
- `platformio_baseline.ini` - Configuración PlatformIO

### **Python (GUI):**
- `interface_baseline.py` - Interfaz gráfica completa con telemetría

## ⚙️ **Configuración Conocida que Funciona:**

```
BLUETOOTH:
- Módulo: LinkSprite Bluetooth Classic (SPP UUID 00001101)
- Arduino Pins: RX=4, TX=5
- Baudios: Arduino 38400 ↔ Bluetooth ↔ PC 9600
- Puerto: COM6 (Windows)

MOTOR CONTROL:
- PWM_LH: Pin 5, FWD_LH: Pin 7, REV_LH: Pin 8, BRAKE_LH: Pin 11  
- PWM_RH: Pin 6, FWD_RH: Pin 9, REV_RH: Pin 10, BRAKE_RH: Pin 12
- Rango PWM: 50-255 (50 mínimo para arranque)

COMANDOS:
- FORWARD,XXX (XXX = PWM 50-255)
- LEFT,XXX / RIGHT,XXX (XXX = velocidad giro)
- BACKWARD,XXX / STOP / PING
```

## 🔍 **Problemas Resueltos:**
- ✅ Puerto COM bloqueado por procesos Python residuales
- ✅ Parsing de telemetría DATA,pwm_lh,pwm_rh,0,0 formato correcto
- ✅ Actualización de GUI en tiempo real con threading
- ✅ Eliminación de "RAMPA" por valores PWM reales
- ✅ Control PWM variable con botones incrementales

## 🚀 **Para Futuras Mejoras:**
Esta versión baseline sirve como punto de partida estable para:
- Rampa de aceleración suave
- Control independiente de motores 
- Gráficos de telemetría en tiempo real
- Secuencias automáticas de movimiento
- Integración de sensores Hall
- Auto-stop de seguridad

---
**NOTA:** Siempre volver a esta versión si las mejoras experimentales fallan.
