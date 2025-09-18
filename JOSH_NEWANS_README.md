# 🤖 JOSH NEWANS MOTOR CONTROL

## Descripción
Esta implementación está basada en la arquitectura del repositorio **josh newans ros_arduino_bridge** pero adaptada para funcionar con tu hardware actual manteniendo las mismas conexiones y pines.

## 🎯 Características Principales

### ✅ Compatible con Josh Newans Protocol
- **Comando 'o'**: `o <PWM1> <PWM2>` - Control PWM directo (-255 a 255)
- **Comando 'r'**: Reset/parar motores
- **Comando 'p'**: Ping test
- **Comando 'b'**: Obtener baudrate
- **Auto-stop**: Parada automática después de 2 segundos sin comandos

### 🔧 Hardware Mantenido
- **Pin 9**: Motor Izquierdo (PWM_LH)
- **Pin 6**: Motor Derecho (PWM_RH)  
- **Baudrate**: 38400 (compatible con tu interfaz actual)
- **Driver**: ZS-X11H (sin cambios)

### 🖥️ Interfaz Mejorada
- **Diseño con tabs**: Control, Conexión, Log
- **Control individual**: Sliders para cada motor
- **Control combinado**: Botones para movimientos básicos
- **Telemetría en tiempo real**: Visualización de estados
- **Log completo**: Toda la comunicación registrada

## 📁 Archivos Creados

```
josh-newans-motor-control/
├── src/josh_newans_main.cpp          # Firmware Arduino
├── python/josh_newans_interface.py   # Interfaz Python
├── JOSH_NEWANS_README.md            # Este archivo
└── test_josh_newans.py              # Script de prueba
```

## 🚀 Instalación y Uso

### 1. Subir Firmware Arduino
```bash
# Cambiar main.cpp en platformio.ini
# Reemplazar src/main.cpp con src/josh_newans_main.cpp
cp src/josh_newans_main.cpp src/main.cpp
platformio run --target upload
```

### 2. Ejecutar Interfaz Python
```bash
cd python
python josh_newans_interface.py
```

### 3. Conexión Rápida
1. Click en "🔌 Quick Connect COM12"
2. Debería aparecer "✅ Connected"
3. Probar con "📡 Ping" - debe responder "PONG"

## 🎮 Comandos Josh Newans

### Comandos Básicos
```
o 100 100    # Ambos motores a PWM 100
o -50 50     # Giro izquierda (izq atrás, der adelante)
o 0 0        # Parar motores
r            # Reset completo
p            # Ping test
b            # Mostrar baudrate
```

### Formato de Respuesta
```
DATA,100,100,12345,ENABLED    # Telemetría: PWM_L,PWM_R,tiempo,estado
PONG                          # Respuesta a ping
38400                         # Respuesta a baudrate
PWM_SET: L=100 R=100         # Confirmación de comando PWM
```

## 🔄 Diferencias con Sistema Anterior

| Aspecto | Sistema Anterior | Josh Newans |
|---------|------------------|-------------|
| **Comandos** | `ANALOG_SPEED,PWM1,PWM2` | `o PWM1 PWM2` |
| **Protocolo** | Personalizado | Estándar Josh Newans |
| **Terminador** | `\\n` | `\\r` (carriage return) |
| **Auto-stop** | Customizado | 2 segundos estándar |
| **Telemetría** | `DATA,PWM1,PWM2` | `DATA,PWM1,PWM2,tiempo,estado` |

## 🧪 Pruebas de Funcionamiento

### Test 1: Conexión Básica
```python
# En interfaz Python:
1. Conectar a COM12
2. Enviar comando "p"
3. Verificar respuesta "PONG"
```

### Test 2: Control Motor Individual
```python
# Motor izquierdo:
o 100 0      # Solo izquierdo
o 0 100      # Solo derecho
o 0 0        # Parar
```

### Test 3: Movimientos Básicos
```python
o 100 100    # Adelante
o -100 -100  # Atrás
o -50 50     # Giro izquierda
o 50 -50     # Giro derecha
```

## ⚙️ Configuración Avanzada

### Modificar Auto-stop
```cpp
// En josh_newans_main.cpp línea 15:
#define AUTO_STOP_INTERVAL 5000  // 5 segundos en lugar de 2
```

### Cambiar Máximo PWM
```cpp
// En josh_newans_main.cpp función setMotorSpeed():
if (speed > 200) speed = 200;  // Limitar a 200 en lugar de 255
```

### Personalizar Telemetría
```cpp
// En función sendTelemetry():
Serial.print("CUSTOM,");
Serial.print(current_pwm_left);
// Añadir más datos...
```

## 🔧 Troubleshooting

### Problema: No conecta
- Verificar puerto COM12 disponible
- Verificar baudrate 38400
- Verificar cable USB

### Problema: No responde a comandos
- Verificar terminador `\\r`
- Verificar formato de comando
- Revisar log de comunicación

### Problema: Motores no se mueven
- Verificar conexiones hardware
- Verificar alimentación motores
- Probar comando `o 200 200` para mayor PWM

## 📚 Referencias

- **Repositorio Original**: https://github.com/joshnewans/ros_arduino_bridge
- **Josh Newans YouTube**: Control de motores y ROS
- **Documentación**: Ver README-orig.md en repositorio original

## 🎯 Ventajas del Sistema Josh Newans

1. **✅ Protocolo estándar**: Ampliamente usado en robótica
2. **✅ Simplicidad**: Comandos de una letra
3. **✅ Compatibilidad**: Fácil integración con ROS
4. **✅ Seguridad**: Auto-stop integrado
5. **✅ Telemetría**: Datos estructurados
6. **✅ Extensibilidad**: Fácil añadir encoders, sensores

## 🔄 Migración desde Sistema Anterior

Para volver al sistema anterior:
```bash
git checkout pwm-control-fine-tuning
# O restaurar main.cpp original
```

Para mantener Josh Newans:
```bash
# Ya estás en el branch correcto
git add .
git commit -m "Josh Newans motor control implementation"
```

---

**🎉 ¡Disfruta del control de motores estilo Josh Newans!**