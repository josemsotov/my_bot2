# Implementación de Control PID - Motor Interface v4

## Resumen de Cambios

Este documento describe la implementación del control PID basado en el código de referencia del "youtuber francés" adaptado a nuestro sistema diferencial ZS-X11H.

## Diferencias Principales Implementadas

### 1. **Control de Lazo Cerrado con PID**
- **Código Original**: Solo control de lazo abierto (PWM directo)
- **Código Nuevo**: Control PID completo con feedback de sensores Hall
- **Funcionamiento**: El sistema ajusta automáticamente el PWM para mantener velocidad constante

### 2. **Método de Cálculo de Feedback**
- **Referencia**: Mide tiempo entre pulsos Hall consecutivos (feedback instantáneo)
- **Implementación**: Mantiene ambos métodos:
  - Feedback instantáneo para PID (tiempo entre pulsos)
  - Cálculo RPM promedio para telemetría

### 3. **Variables PID por Motor**
```cpp
// Motor Izquierdo (LH)
float target_lh, error_lh, prevErr_lh, errSum_lh;
float P_lh, I_lh, D_lh, pid_lh;

// Motor Derecho (RH)  
float target_rh, error_rh, prevErr_rh, errSum_rh;
float P_rh, I_rh, D_rh, pid_rh;
```

### 4. **Constantes PID Ajustables**
```cpp
float kp = 0.15, ki = 0.7, kd = 0.001;   // Basadas en código de referencia
float maxSum = 50.0;                      // Límite integrador
float fb_min = 104.0, fb_max = 46.0;     // Rango mapeo feedback (ms)
float trgt_min = 12.0, trgt_max = 25.0;  // Rango target (equivalente PWM)
```

## Nuevos Comandos Bluetooth

### Comandos PID
- **`PID_ON,target_lh,target_rh`**: Activar PID con targets específicos
- **`PID_OFF`**: Desactivar control PID
- **`PID_TARGET,target_lh,target_rh`**: Cambiar targets en tiempo real
- **`PID_TUNE,kp,ki,kd`**: Ajustar parámetros PID

### Ejemplos de Uso
```
PID_ON,15.0,15.0          # Activar PID con target 15 para ambos motores
PID_TARGET,20.0,15.0      # Cambiar targets (diferencial)
PID_TUNE,0.2,0.8,0.002    # Ajustar parámetros PID
PID_OFF                   # Desactivar PID
```

## Telemetría Extendida

### Formato de Datos
```
DATA,pwm_lh,pwm_rh,rpm_lh,rpm_rh,kmh_lh,kmh_rh,pulses_lh,pulses_rh,pid_enabled,target_lh,target_rh,feedback_lh,feedback_rh,error_lh,error_rh
```

### Nuevos Datos PID
- **`pid_enabled`**: 1 si PID activo, 0 si inactivo
- **`target_lh/rh`**: Velocidad objetivo para cada motor
- **`feedback_lh/rh`**: Feedback instantáneo (tiempo entre pulsos mapeado)
- **`error_lh/rh`**: Error actual (target - feedback)

## Interfaz Python Actualizada

### Nuevos Controles
- **Sección Control PID**: Botones ON/OFF, campos de target y tuning
- **Información PID**: Muestra estado, targets, feedback y errores en tiempo real
- **Funciones nuevas**:
  - `enable_pid()`: Activar PID
  - `disable_pid()`: Desactivar PID  
  - `set_pid_target()`: Cambiar targets
  - `tune_pid()`: Ajustar parámetros

### Campos de Entrada
- **Target LH/RH**: Velocidad objetivo para cada motor
- **Kp, Ki, Kd**: Parámetros PID ajustables desde interfaz

## Diferencias vs Código de Referencia

### Mantenido del Original
1. **Lógica PID**: Cálculo P, I, D idéntico
2. **Método de feedback**: Tiempo entre pulsos Hall
3. **Mapeo de feedback**: Conversión ms a valor equivalente PWM
4. **Constantes iniciales**: Kp=0.15, Ki=0.7, Kd=0.001

### Adaptaciones Realizadas
1. **Sistema dual**: PID independiente para cada motor (LH/RH)
2. **Pines ZS-X11H**: Mantiene asignación de pines optimizada
3. **Modo híbrido**: PID opcional, mantiene control manual
4. **Telemetría completa**: Datos PID + datos tradicionales

## Uso del Sistema

### Modo Manual (Original)
- Los comandos FORWARD, LEFT, RIGHT funcionan igual
- Control PWM directo sin feedback automático

### Modo PID (Nuevo)
1. Activar con `PID_ON` desde interfaz
2. Sistema mantiene velocidad constante automáticamente
3. Ajustar targets en tiempo real
4. Monitoreo de error y feedback

### Transición Entre Modos
- **Manual → PID**: Activar mantiene dirección de motores
- **PID → Manual**: Desactivar preserva último PWM aplicado
- **STOP**: Funciona en ambos modos, resetea variables PID

## Calibración y Ajuste

### Parámetros de Mapeo
```cpp
fb_min = 104.0, fb_max = 46.0     // Rango tiempo entre pulsos (ms)
trgt_min = 12.0, trgt_max = 25.0  // Rango equivalente PWM
```

### Sugerencias de Tuning
1. **Kp**: Controla respuesta inmediata (incrementar si lento)
2. **Ki**: Elimina error estacionario (incrementar si no alcanza target)
3. **Kd**: Reduce oscilaciones (incrementar si inestable)

## Estado del Proyecto

- ✅ **Control PID implementado** para ambos motores
- ✅ **Telemetría completa** con datos PID en tiempo real  
- ✅ **Interfaz gráfica** con controles PID
- ✅ **Compatibilidad** mantiene funcionalidad original
- ✅ **Sistema dual** permite alternar entre manual y automático

## Próximos Pasos

1. **Pruebas físicas** con motores ZS-X11H reales
2. **Calibración** de parámetros fb_min/fb_max según hardware
3. **Optimización** de constantes PID según respuesta del sistema
4. **Documentación** de valores óptimos encontrados
