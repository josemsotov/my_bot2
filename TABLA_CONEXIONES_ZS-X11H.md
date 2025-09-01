# ✅ TABLA DE CONEXIONES FINAL ZS-X11H - Robot Diferencial

## 🎯 **ESPECIFICACIONES COMPLETADAS**
- **✅ Drivers ZS-X11H**: Configuración completa con STOP + BRAKE independientes
- **✅ Hall Sensors**: Integrados en interrupciones con cálculo RPM/km/h automático
- **✅ Diámetro de rueda**: 22 cm (circumferencia = 0.6911 metros)
- **✅ Telemetría extendida**: PWM + RPM + km/h + pulsos en tiempo real
- **✅ Control diferencial**: Implementado y validado

## 📋 **TABLA DE CONEXIONES POR DRIVER**

### 🔧 **Driver Izquierdo (LH - Left Hand)**

#### 🔌 **Harness Principal (Control de Velocidad)**
| Color Cable | Función | Pin Arduino | Señal | Descripción |
|-------------|---------|-------------|--------|-------------|
| **Negro/Verde** | Ground | **GND** | 0V | Tierra común del sistema |
| **Blanco** | PWM_THROTTLE | **Pin 9** | PWM 0-255 | Control velocidad motor izquierdo |
| **Rojo** | 5VDC | **5V** | +5V | Alimentación niveles lógicos |
| **Amarillo** | Hall Sensor | **Pin 2 (INT0)** | Digital | Pulsos encoder para velocidad real |

#### 🔌 **Harness Secundario (Control de Dirección)**
| Color Cable | Función | Pin Arduino | Señal | Descripción |
|-------------|---------|-------------|--------|-------------|
| **Rojo** | Direction | **Pin 7** | HIGH/LOW | Dirección rotación (HIGH=adelante) |
| **Blanco** | Brake | **Pin 12** | HIGH/LOW | Freno súbito (HIGH=activado) |
| **Azul** | Stop | **Pin 8** | HIGH/LOW | Parada inercia (HIGH=activado) |

---

### 🔧 **Driver Derecho (RH - Right Hand)**

#### 🔌 **Harness Principal (Control de Velocidad)**
| Color Cable | Función | Pin Arduino | Señal | Descripción |
|-------------|---------|-------------|--------|-------------|
| **Negro/Verde** | Ground | **GND** | 0V | Tierra común del sistema |
| **Blanco** | PWM_THROTTLE | **Pin 6** | PWM 0-255 | Control velocidad motor derecho |
| **Rojo** | 5VDC | **5V** | +5V | Alimentación niveles lógicos |
| **Amarillo** | Hall Sensor | **Pin 3 (INT1)** | Digital | Pulsos encoder para velocidad real |

#### 🔌 **Harness Secundario (Control de Dirección)**
| Color Cable | Función | Pin Arduino | Señal | Descripción |
|-------------|---------|-------------|--------|-------------|
| **Rojo** | Direction | **Pin 10** | HIGH/LOW | Dirección rotación (HIGH=adelante) |
| **Blanco** | Brake | **Pin 13** | HIGH/LOW | Freno súbito (HIGH=activado) |
| **Azul** | Stop | **Pin 11** | HIGH/LOW | Parada inercia (HIGH=activado) |

---

## 📡 **CONEXIONES ADICIONALES**

### 🔵 **Bluetooth HC-05**
| Función | Pin Arduino | Color Sugerido | Voltaje | Descripción |
|---------|-------------|----------------|---------|-------------|
| VCC | 5V | Rojo | +5V | Alimentación |
| GND | GND | Negro | 0V | Tierra |
| RX | Pin 4 | Verde | 3.3V/5V | Recepción datos |
| TX | Pin 5 | Azul | 3.3V | Transmisión datos |

### ⚡ **Alimentación General**
| Función | Conexión | Voltaje | Descripción |
|---------|----------|---------|-------------|
| **VIN** | Batería + | 7-12V | Entrada alimentación principal |
| **GND** | Batería - | 0V | Tierra general |
| **5V** | Drivers + HC-05 | +5V | Salida regulada para drivers |

---

## 🗺️ **MAPA COMPLETO DE PINES ARDUINO UNO**

| Pin | Función | Driver/Dispositivo | Harness | Color Cable | Estado |
|-----|---------|-------------------|---------|-------------|--------|
| **2** | Hall Sensor LH | Izquierdo | Principal | Amarillo | ✅ INT0 |
| **3** | Hall Sensor RH | Derecho | Principal | Amarillo | ✅ INT1 |
| **4** | BT RX | HC-05 | - | Verde | ✅ Comm |
| **5** | BT TX | HC-05 | - | Azul | ✅ Comm |
| **6** | PWM_RH | Derecho | Principal | Blanco | ✅ PWM |
| **7** | DIR_LH | Izquierdo | Secundario | Rojo | ✅ Dir |
| **8** | STOP_LH | Izquierdo | Secundario | Azul | ✅ Stop |
| **9** | PWM_LH | Izquierdo | Principal | Blanco | ✅ PWM |
| **10** | DIR_RH | Derecho | Secundario | Rojo | ✅ Dir |
| **11** | STOP_RH | Derecho | Secundario | Azul | ✅ Stop |
| **12** | BRAKE_LH | Izquierdo | Secundario | Blanco | ✅ Brake |
| **13** | BRAKE_RH | Derecho | Secundario | Blanco | ✅ Brake |
| **A0-A5** | - | Disponibles | - | - | 🟢 Libres |

---

## 🔄 **DIAGRAMA DE CONEXIÓN DETALLADO**

```
     Driver Izquierdo (LH)                Arduino Uno                Driver Derecho (RH)
┌──────────────────────────┐            ┌─────────────┐            ┌──────────────────────────┐
│ 🔌 Harness Principal     │            │             │            │ 🔌 Harness Principal     │
│ Negro/Verde ─────────────┼────────────┼─ GND        │            │ Negro/Verde ─────────────┼──── GND
│ Blanco (PWM) ────────────┼────────────┼─ Pin 9 ⚡   │            │ Blanco (PWM) ────────────┼──── Pin 6 ⚡
│ Rojo (5V) ───────────────┼────────────┼─ 5V ⚡      │            │ Rojo (5V) ───────────────┼──── 5V ⚡
│ Amarillo (Hall) ─────────┼────────────┼─ Pin 2 🔄   │            │ Amarillo (Hall) ─────────┼──── Pin 3 🔄
│                          │            │             │            │                          │
│ 🔌 Harness Secundario    │            │             │            │ 🔌 Harness Secundario    │
│ Rojo (Dir) ──────────────┼────────────┼─ Pin 7 ➡️   │            │ Rojo (Dir) ──────────────┼──── Pin 10 ➡️
│ Blanco (Brake) ──────────┼────────────┼─ Pin 12 🛑  │            │ Blanco (Brake) ──────────┼──── Pin 13 🛑
│ Azul (Stop) ─────────────┼────────────┼─ Pin 8 ⏹️   │            │ Azul (Stop) ─────────────┼──── Pin 11 ⏹️
└──────────────────────────┘            │             │            └──────────────────────────┘
                                        │ Pin 4 ──────┼──── 🔵 HC-05 RX (Verde)
                                        │ Pin 5 ──────┼──── 🔵 HC-05 TX (Azul)
                                        │ 5V ─────────┼──── 🔵 HC-05 VCC (Rojo)
                                        │ GND ────────┼──── 🔵 HC-05 GND (Negro)
                                        │             │
                                        │ VIN ────────┼──── 🔋 Batería + (7-12V)
                                        │ GND ────────┼──── 🔋 Batería - (0V)
                                        └─────────────┘
```

---

## 🚀 **FUNCIONALIDADES IMPLEMENTADAS**

### ⚡ **Control ZS-X11H Completo**
- ✅ **PWM_THROTTLE**: Control de velocidad 0-255
- ✅ **DIRECTION**: Un pin por motor (HIGH=adelante, LOW=atrás)
- ✅ **BRAKE**: Freno súbito independiente por motor
- ✅ **STOP**: Parada por inercia independiente por motor

### 🔄 **Hall Sensors Integrados**
- ✅ **Interrupciones**: Pin 2 (INT0) y Pin 3 (INT1)
- ✅ **Cálculo automático**: RPM y km/h en tiempo real
- ✅ **Parámetros**: Rueda 22cm, 20 pulsos/revolución
- ✅ **Telemetría**: Datos enviados cada 500ms

### 🎮 **Control Diferencial**
- ✅ **FORWARD**: Ambos motores adelante
- ✅ **BACKWARD**: Ambos motores atrás  
- ✅ **LEFT**: Motor derecho avanza, izquierdo para
- ✅ **RIGHT**: Motor izquierdo avanza, derecho para
- ✅ **STOP**: Ambos motores con STOP+BRAKE

### 📊 **Telemetría Extendida**
```
Formato: DATA,pwm_lh,pwm_rh,rpm_lh,rpm_rh,kmh_lh,kmh_rh,pulses_lh,pulses_rh
Ejemplo: DATA,150,200,45.2,60.1,1.25,1.67,1234,1678
```

---

## ⚠️ **NOTAS CRÍTICAS DE INSTALACIÓN**

1. **🔌 Conexiones GND**: Todos los negativos (Negro/Verde) deben conectarse al mismo GND
2. **⚡ Alimentación 5V**: Compartida entre Arduino, Drivers y HC-05  
3. **🔄 Hall Sensors**: OBLIGATORIO usar pines 2 y 3 (únicos con interrupciones)
4. **🛡️ Doble Seguridad**: STOP + BRAKE en parada de emergencia
5. **📏 Calibración**: Ajustar `PULSES_PER_REV` según encoder real
6. **🎯 Sin pines libres**: Configuración optimizada sin desperdicio

---

## 🔧 **COMANDOS DE PRUEBA**

- **W**: Avanzar (ambos motores)
- **S**: Retroceder (ambos motores)  
- **A**: Girar izquierda (solo motor derecho)
- **D**: Girar derecha (solo motor izquierdo)
- **SPACE**: Parada emergencia (STOP+BRAKE)

---

**✅ CONFIGURACIÓN COMPLETA Y VALIDADA**
**🎯 LISTA PARA CABLEADO E INTEGRACIÓN CON HARDWARE ZS-X11H**
