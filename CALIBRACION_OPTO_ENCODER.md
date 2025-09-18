# 🔬 CALIBRACIÓN CON OPTO ENCODER

## 📋 DESCRIPCIÓN
Sistema de calibración física para determinar la cantidad exacta de pulsos por revolución (PPR) de tus motores específicos usando un opto encoder externo como referencia.

## 🎯 OBJETIVO
Obtener el valor PPR real y preciso de tus motores midiendo físicamente:
- **Pulsos del motor driver** (entrada variable)
- **Revoluciones reales del motor** (referencia con opto encoder)

## 🔌 CONEXIONES HARDWARE

### Pines del Arduino Uno
```
Pin 4: Opto Encoder (1 pulso por revolución)
Pin 5: Pulsos del Motor Driver
Pin 9: PWM Motor Izquierdo
Pin 6: PWM Motor Derecho  
```

### Esquema de Conexión
```
[Motor Driver] -----> Pin 5 (Pulsos del driver)
     |
     v
[Motor con Rueda]
     |
     v
[Opto Encoder] -----> Pin 4 (1 pulso/revolución)
```

### Detalles de Conexión

#### Opto Encoder (Pin 4)
- **Función:** Detectar revoluciones completas del motor
- **Señal:** 1 pulso por cada revolución completa
- **Conexión:** 
  - VCC → 5V Arduino
  - GND → GND Arduino  
  - OUT → Pin 4 Arduino
- **Pull-up interno:** Habilitado en el código

#### Pulsos Motor Hall (Pin 3)
- **Función:** Contar pulsos de los sensores Hall del motor derecho
- **Señal:** Pulsos del sensor Hall integrado en el motor
- **Conexión:** Ya conectado al Pin 3 (INT1) - Motor derecho
- **Pull-up interno:** Habilitado en el código

## 🛠️ COMANDOS FIRMWARE

### Diagnóstico de Pines
```
D
```
**Respuesta:** Estado actual de todos los pines de sensores

### Iniciar Calibración
```
C
```
**Respuesta:** `CALIBRATION_STARTED: Connect opto encoder to pin 4, using RIGHT motor Hall sensor (pin 3)`

### Detener Calibración
```
S
```
**Respuesta:** `CALIBRATION_STOPPED`

### Obtener Resultados
```
R
```
**Respuesta:** `CALIBRATION_RESULT: 87.50 PPR (350 pulses / 4 revolutions)`

## 🖥️ INTERFAZ GRÁFICA

### Sección "🔬 CALIBRACIÓN OPTO ENCODER"

#### Controles Principales
- **"▶️ Iniciar Calibración"** - Comando `C`
- **"⏹️ Detener Calibración"** - Comando `S`  
- **"📊 Ver Resultados"** - Comando `R`
- **"✅ Aplicar PPR Calculado"** - Usar valor calculado

#### Indicadores en Tiempo Real
- **Pulsos del motor:** Contador de pulsos recibidos
- **Revoluciones:** Contador de revoluciones completas
- **PPR Calculado:** Resultado de pulsos ÷ revoluciones
- **Estado:** 🟢 Activo / 🔴 Detenido / ⚪ Desactivado

#### Instrucciones Visuales
```
📌 Conexiones:
• Pin 4: Opto encoder (1 pulso por revolución)
• Pin 5: Pulsos del motor driver
```

## 🔬 PROCEDIMIENTO DE CALIBRACIÓN

### 1. Preparación Hardware
1. **Conectar opto encoder** al pin 4 del Arduino
2. **Conectar señal de pulsos** del motor driver al pin 5
3. **Verificar alimentación** del opto encoder (5V/GND)
4. **Subir firmware** con funciones de calibración

### 2. Preparación Software
1. **Abrir interface_fix.py**
2. **Conectar al Arduino** (COM12)
3. **Verificar comunicación** (ping test)
4. **Ir a sección "🔬 CALIBRACIÓN OPTO ENCODER"**

### 3. Proceso de Calibración
1. **Hacer clic "▶️ Iniciar Calibración"**
2. **Activar motor** a velocidad constante (PWM moderado)
3. **Observar contadores** en tiempo real:
   - Pulsos del motor incrementando
   - Revoluciones incrementando cada vuelta completa
4. **Permitir varias revoluciones** (mínimo 3-5 para precisión)
5. **Hacer clic "⏹️ Detener Calibración"**
6. **Ver resultado** calculado automáticamente

### 4. Aplicar Resultado
1. **Verificar PPR calculado** (debe ser razonable)
2. **Hacer clic "✅ Aplicar PPR Calculado"**
3. **Confirmar aplicación** en sección PPR
4. **Valor se guarda** automáticamente en EEPROM

## 📊 MENSAJES DEL SISTEMA

### Inicio de Calibración
```
CALIBRATION_STARTED: Connect opto encoder to pin 4, motor pulses to pin 5
CALIBRATION_INFO: Run motor at constant speed and observe full revolutions
```

### Durante la Calibración
```
REVOLUTION_DETECTED: 1
MOTOR_PULSE_COUNT: 100
REVOLUTION_DETECTED: 2  
MOTOR_PULSE_COUNT: 200
```

### Fin de Calibración
```
CALIBRATION_STOPPED
CALIBRATION_SUMMARY: 350 motor pulses, 4 revolutions in 8500 ms
CALCULATED_PPR: 87.50 pulses/revolution
```

### Resultados
```
CALIBRATION_RESULT: 87.50 PPR (350 pulses / 4 revolutions)
```

## 🧮 CÁLCULOS

### Fórmula PPR
```
PPR = Total_Pulsos_Motor / Total_Revoluciones
```

### Ejemplo Práctico
```
Pulsos contados: 350
Revoluciones: 4
PPR = 350 ÷ 4 = 87.5 pulsos/revolución
```

### Precisión
- **Mínimo recomendado:** 3 revoluciones
- **Óptimo:** 5-10 revoluciones
- **Redondeo:** A entero más cercano para aplicar

## ⚠️ CONSIDERACIONES IMPORTANTES

### Velocidad del Motor
- **Usar velocidad constante y moderada** (PWM 50-150)
- **Evitar aceleración/desaceleración** durante calibración
- **Permitir estabilización** antes de iniciar conteo

### Opto Encoder
- **1 pulso por revolución exactamente**
- **Posición fija** relativa al eje del motor
- **Señal limpia** sin rebotes (usar pull-up)

### Ambiente de Calibración
- **Motor sin carga** o carga constante
- **Superficie estable** para evitar vibraciones
- **Iluminación adecuada** para opto encoder

## 🚨 SOLUCIÓN DE PROBLEMAS

### No se Detectan Revoluciones
- **Verificar conexión** opto encoder → Pin 4
- **Comprobar alimentación** (5V/GND)
- **Verificar alineación** sensor con marca/ranura
- **Probar manualmente** girando eje lentamente

### No se Detectan Pulsos del Motor
- **Verificar conexión** driver → Pin 5
- **Comprobar señal del driver** (debe ser digital)
- **Verificar que motor esté activo** (PWM > 0)

### PPR Calculado Irreal
- **Verificar que motor gire** completas revoluciones
- **Comprobar que opto detecte** 1 pulso por vuelta
- **Repetir calibración** con más revoluciones
- **Verificar conexiones** y alimentación

### Contadores No Incrementan
- **Detener y reiniciar** calibración
- **Verificar estado** en interfaz (debe estar 🟢 Activo)
- **Comprobar comunicación** con Arduino

## 📈 VALORES TÍPICOS

### Motores Paso a Paso
- **Motores NEMA:** 200-400 PPR
- **Microstepping:** 800-3200 PPR

### Motores DC con Encoder
- **Encoders simples:** 20-100 PPR
- **Encoders cuadráticos:** 100-1000 PPR
- **Alta resolución:** 1000+ PPR

### Motores con Reductores
- **Reducer 1:10:** PPR_motor × 10
- **Reducer 1:50:** PPR_motor × 50

## 📝 REGISTRO DE CALIBRACIÓN

### Formato Recomendado
```
Fecha: 18/09/2024
Motor: [Modelo/Tipo]
Driver: [Modelo/Configuración]
Opto Encoder: [Modelo]
Velocidad PWM: 100
Revoluciones: 5
Pulsos Contados: 437
PPR Calculado: 87.4
PPR Aplicado: 87
Notas: Calibración exitosa, motor estable
```

## 🔗 ARCHIVOS RELACIONADOS
- `src/main.cpp` - Firmware con funciones de calibración
- `src/robot_config.h` - Definición de pines de calibración  
- `python/interface_fix.py` - Interfaz con controles de calibración
- `CONFIGURACION_PPR.md` - Sistema general de configuración PPR