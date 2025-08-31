# 🤖 Motor Interface V4 - Control de Robot Diferencial

Sistema de control para robot diferencial con dos motores de hoverboard mediante comunicación Bluetooth.

## 🚀 Características

- **Control diferencial** con PWM variable (50-255)
- **Interfaz gráfica Python** con telemetría en tiempo real
- **Comunicación Bluetooth estable** (LinkSprite Classic)
- **Controles incrementales** Avanzar+/Avanzar- 
- **Telemetría completa** cada 300ms
- **Sistema de backup** y restauración de versiones

## 🔧 Hardware

- **Arduino Uno** con firmware de control
- **LinkSprite Bluetooth Classic** (pines 4,5)
- **2x Motores hoverboard** con drivers ZS-X11H
- **Configuración:** Arduino 38400 ↔ Bluetooth ↔ PC 9600

## 📱 Controles

| Control | Función |
|---------|---------|
| **▲+ Avanzar+** | Incrementa PWM +25 y avanza |
| **▲- Avanzar-** | Decrementa PWM -25 y avanza |
| **◄ Girar LH** | Giro diferencial izquierda |
| **Girar RH ►** | Giro diferencial derecha |
| **▼ Retroceder** | Movimiento hacia atrás |
| **■ PARADA** | Freno completo |

## 📊 Telemetría

- **PWM actual** de ambos motores
- **HEARTBEAT** cada 1000ms
- **Confirmaciones** RECIBIDO para comandos
- **Datos** DATA,pwm_lh,pwm_rh,0,0 cada 300ms

## 🛠️ Instalación

### Arduino
```bash
pio run -e uno --target upload
```

### Python Interface
```bash
cd python
python interface.py
```

## 📁 Estructura del Proyecto

```
motor_interface_v4/
├── src/main.cpp              # Firmware Arduino
├── python/interface.py       # Interfaz gráfica
├── backup_baseline/          # Versión baseline estable
├── platformio.ini           # Configuración PlatformIO
├── RESTORE_BASELINE.bat     # Script restauración
└── CREATE_BACKUP.bat        # Script backup
```

## 🔄 Comandos de Comunicación

| Comando | Parámetro | Descripción |
|---------|-----------|-------------|
| `FORWARD,XXX` | PWM 50-255 | Avanzar con PWM específico |
| `LEFT,XXX` | Velocidad | Giro izquierda |
| `RIGHT,XXX` | Velocidad | Giro derecha |
| `BACKWARD,XXX` | Velocidad | Retroceder |
| `STOP` | - | Parada completa |
| `PING` | - | Test de comunicación |

## 🚧 Versión Baseline

Esta es la **versión baseline estable** que incluye:
- ✅ Control PWM variable funcional
- ✅ Telemetría en tiempo real
- ✅ Comunicación Bluetooth estable
- ✅ Todos los controles operativos

## 🔮 Futuras Mejoras

- [ ] Rampa de aceleración suave
- [ ] Control independiente de motores
- [ ] Gráficos de telemetría
- [ ] Secuencias automáticas
- [ ] Integración sensores Hall
- [ ] Auto-stop de seguridad

## 👨‍💻 Autor

**Jose M Soto** - [josemsotov@gmail.com](mailto:josemsotov@gmail.com)

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para detalles.
