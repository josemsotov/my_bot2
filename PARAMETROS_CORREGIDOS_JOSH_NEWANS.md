# 🎯 PARÁMETROS CORREGIDOS PARA ADAPTACIÓN JOSH NEWANS

## 📊 **DATOS ACTUALIZADOS DE TU SISTEMA**

```yaml
✅ CONFIGURACIÓN REAL:
Encoder Resolution: 90 pulsos/revolución (no 20)
Diámetro de Rueda: 20 cm (no 22 cm)
Wheelbase: 70 cm entre ruedas  
Baudrate: 57600 (adoptar de Josh Newans)
Gear Reduction: No hay (1:1)
Arquitectura Encoder: Hall sensors simples
```

## 🔢 **CÁLCULOS DE CONVERSIÓN ACTUALIZADOS**

### ⚡ **Factor de Conversión de Encoder**
```cpp
// Conversión de encoder counts
#define JOSH_PULSES_PER_REV 8384
#define YOUR_PULSES_PER_REV 90
#define ENCODER_CONVERSION_FACTOR (JOSH_PULSES_PER_REV / YOUR_PULSES_PER_REV)
// ENCODER_CONVERSION_FACTOR = 93.16

// Para comandos de velocidad:
int your_target_speed = josh_target_speed / 93.16;
```

### 🔄 **Factor de Conversión de Rueda**
```cpp
// Conversión de diámetro
#define JOSH_WHEEL_DIAMETER_M 0.1524  // 6 inches = 15.24 cm
#define YOUR_WHEEL_DIAMETER_M 0.20    // 20 cm
#define WHEEL_CONVERSION_FACTOR (YOUR_WHEEL_DIAMETER_M / JOSH_WHEEL_DIAMETER_M)
// WHEEL_CONVERSION_FACTOR = 1.312

// Circunferencias
#define JOSH_CIRCUMFERENCE_M 0.4785   // 15.24cm * π
#define YOUR_CIRCUMFERENCE_M 0.6283   // 20cm * π
```

### 📐 **Factor de Conversión de Wheelbase**
```cpp
// Conversión de wheelbase (distancia entre ruedas)
#define JOSH_WHEELBASE_M 0.2921       // 29.21 cm
#define YOUR_WHEELBASE_M 0.70         // 70 cm  
#define WHEELBASE_CONVERSION_FACTOR (YOUR_WHEELBASE_M / JOSH_WHEELBASE_M)
// WHEELBASE_CONVERSION_FACTOR = 2.396

// Para giros: más wheelbase = radio de giro más grande
```

### 🎯 **Conversión Completa de Odometría**
```cpp
// Distancia por pulso en tu sistema
#define DISTANCE_PER_PULSE_M (YOUR_CIRCUMFERENCE_M / YOUR_PULSES_PER_REV)
// DISTANCE_PER_PULSE_M = 0.6283 / 90 = 0.006981 meters/pulse

// Distancia por pulso en Josh Newans
#define JOSH_DISTANCE_PER_PULSE_M (JOSH_CIRCUMFERENCE_M / JOSH_PULSES_PER_REV)
// JOSH_DISTANCE_PER_PULSE_M = 0.4785 / 8384 = 0.0000571 meters/pulse

// Factor de conversión final para odometría
#define ODOMETRY_CONVERSION_FACTOR (DISTANCE_PER_PULSE_M / JOSH_DISTANCE_PER_PULSE_M)
// ODOMETRY_CONVERSION_FACTOR = 122.26
```

## 🔧 **EQUIVALENCIA HALL SENSORS vs ENCODERS CUADRÁTICOS**

### 📡 **Hall Sensors Simples (Tu Sistema)**
```cpp
// Hall sensor simple: 1 pulso por evento magnético
// Ventajas: Simple, barato, confiable
// Desventajas: Menor resolución, no detecta dirección automáticamente

volatile long left_hall_count = 0L;
volatile long right_hall_count = 0L;

// Interrupt para hall sensor izquierdo
ISR(INT0_vect) {
    left_hall_count++;
}

// Interrupt para hall sensor derecho  
ISR(INT1_vect) {
    right_hall_count++;
}
```

### 🔄 **Encoders Cuadráticos A/B (Josh Newans)**
```cpp
// Encoder cuadrático: 2 señales desfasadas 90°
// Ventajas: Detecta dirección, mayor resolución efectiva
// Desventajas: Más complejo, necesita 2 pines por encoder

// Josh Newans usa lookup table para decodificar dirección
static const int8_t ENC_STATES[] = {0,1,-1,0,-1,0,0,1,1,0,0,-1,0,-1,1,0};
```

### ⚖️ **ESTRATEGIA DE EQUIVALENCIA**

**OPCIÓN 1: Simulación de Encoders Cuadráticos**
```cpp
// Simular comportamiento cuadrático con hall sensors simples
// Usar información de dirección de PWM para determinar signo

volatile long left_enc_pos = 0L;
volatile long right_enc_pos = 0L;
volatile int left_direction = 1;   // 1 = forward, -1 = backward
volatile int right_direction = 1;

ISR(INT0_vect) {
    left_enc_pos += left_direction;
}

ISR(INT1_vect) {
    right_enc_pos += right_direction;
}

// Actualizar dirección basada en comando PWM
void updateEncoderDirections(int left_pwm, int right_pwm) {
    left_direction = (left_pwm >= 0) ? 1 : -1;
    right_direction = (right_pwm >= 0) ? 1 : -1;
}
```

**OPCIÓN 2: Adaptación Directa (RECOMENDADA)**
```cpp
// Mantener sistema simple pero adaptar factores de conversión
// No intentar simular cuadrático, solo escalar valores correctamente

long readEncoder(int i) {
    if (i == LEFT) return left_hall_count;
    else return right_hall_count;
}

// Aplicar factor de conversión en nivel superior
double convertEncoderToJoshEquivalent(long your_count) {
    return your_count * ENCODER_CONVERSION_FACTOR;
}
```

## 🛠️ **PARÁMETROS PID ADAPTADOS**

```cpp
// PID original de Josh Newans
int Josh_Kp = 20;
int Josh_Kd = 12; 
int Josh_Ki = 0;
int Josh_Ko = 50;

// PID adaptado para tu sistema (escalar por factor de encoder)
int Your_Kp = Josh_Kp / ENCODER_CONVERSION_FACTOR;  // 20 / 93.16 = 0.21
int Your_Kd = Josh_Kd / ENCODER_CONVERSION_FACTOR;  // 12 / 93.16 = 0.13
int Your_Ki = Josh_Ki;  // 0 (mantener)
int Your_Ko = Josh_Ko;  // 50 (mantener como base)

// Alternativamente, empezar con valores conservadores
int Conservative_Kp = 2;   // Empezar bajo y ajustar
int Conservative_Kd = 1;   
int Conservative_Ki = 0;
int Conservative_Ko = 50;
```

## 📋 **CONSTANTES DEFINITIVAS PARA TU SISTEMA**

```cpp
// ========================================
// DEFINICIONES ESPECÍFICAS PARA TU ROBOT
// ========================================

// Hardware físico
#define YOUR_WHEEL_DIAMETER_M 0.20      // 20 cm
#define YOUR_WHEELBASE_M 0.70           // 70 cm
#define YOUR_PULSES_PER_REV 90          // 90 pulsos/revolución
#define YOUR_CIRCUMFERENCE_M 0.6283     // 20cm * π

// Factores de conversión
#define ENCODER_SCALE_FACTOR 93.16      // 8384/90
#define WHEEL_SCALE_FACTOR 1.312        // 20/15.24
#define WHEELBASE_SCALE_FACTOR 2.396    // 70/29.21
#define DISTANCE_PER_PULSE_M 0.006981   // 0.6283/90

// Pines (mantener tu configuración actual)
#define PWM_LH_PIN 9
#define PWM_RH_PIN 6  
#define HALL_LH_PIN 2    // INT0
#define HALL_RH_PIN 3    // INT1
#define BAUDRATE 57600   // Adoptar de Josh Newans

// PID inicial conservador
#define INITIAL_KP 2
#define INITIAL_KD 1
#define INITIAL_KI 0
#define INITIAL_KO 50
```

## 🎯 **PRÓXIMOS PASOS SISTEMÁTICOS**

### ✅ **PASO 1: Actualizar Baudrate**
- Cambiar de 38400 a 57600 en firmware
- Actualizar interfaces Python correspondientes

### ✅ **PASO 2: Implementar Factores de Conversión**
- Crear funciones de conversión entre sistemas
- Adaptar comandos de velocidad automáticamente

### ✅ **PASO 3: Adaptar Encoder Driver**
- Modificar para hall sensors simples
- Implementar tracking de dirección

### ✅ **PASO 4: Calibrar PID**
- Empezar con valores conservadores
- Ajustar experimentalmente

### ✅ **PASO 5: Validar Odometría**
- Probar movimientos lineales conocidos
- Verificar giros de ángulos conocidos

¿Procedemos con la implementación de estos cambios paso a paso?