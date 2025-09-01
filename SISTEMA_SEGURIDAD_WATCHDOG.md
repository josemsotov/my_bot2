# Sistema de Seguridad Watchdog - Motor Interface v4

## Resumen del Sistema de Seguridad

Se ha implementado un sistema de seguridad watchdog que detecta automáticamente desconexiones de comunicación y activa una parada de emergencia para proteger el robot.

## Funcionalidades Implementadas

### 🚨 **Watchdog Timer**
- **Timeout**: 3 segundos sin recibir comandos
- **Acción**: Parada automática de motores (STOP + BRAKE + PWM=0)
- **Reseteo**: Automático al recibir cualquier comando

### 🛡️ **Sistema de Parada de Emergencia**
- **Activación inmediata**: Sin rampas ni delays
- **Doble seguridad**: STOP + BRAKE activados simultáneamente
- **Reset completo**: PWM, PID y variables de control a cero
- **Alertas**: Mensajes Bluetooth de estado

### 📡 **Monitoreo de Comunicación**
- **Heartbeat mejorado**: Incluye estado de seguridad
- **Timestamp tracking**: Seguimiento de último comando recibido
- **Estado persistente**: Sistema recuerda parada de seguridad

## Nuevos Comandos Bluetooth

### Comandos de Seguridad
```
WATCHDOG_STATUS     # Verificar estado del watchdog y tiempo transcurrido
RESET_SAFETY        # Resetear manualmente el sistema de seguridad
```

### Respuestas del Sistema
```
EMERGENCY_STOP_ACTIVATED        # Parada de emergencia activada
WATCHDOG_TIMEOUT_SAFETY_STOP    # Timeout del watchdog detectado
SAFETY_STOP_DEACTIVATED         # Sistema de seguridad desactivado
WATCHDOG_TIME:XXXXms_NORMAL     # Estado normal con tiempo transcurrido
WATCHDOG_TIME:XXXXms_SAFETY_ACTIVE  # Estado de seguridad activo
```

## Telemetría Extendida

### Nuevo Formato de Datos
```
DATA,pwm_lh,pwm_rh,rpm_lh,rpm_rh,kmh_lh,kmh_rh,pulses_lh,pulses_rh,pid_enabled,target_lh,target_rh,feedback_lh,feedback_rh,error_lh,error_rh,safety_stop
```

### Campo de Seguridad
- **safety_stop**: `1` si parada de seguridad activa, `0` si normal
- **Actualización**: Tiempo real cada 500ms

## Interfaz Python Actualizada

### Variables de Telemetría
- **safety_stop**: Muestra "🚨 ACTIVO" o "✅ Normal"
- **Integración visual**: Estado visible en tiempo real

### Funciones Nuevas
```python
check_watchdog_status()    # Verificar estado del watchdog
reset_safety_system()      # Resetear sistema de seguridad
update_telemetry_labels_with_safety()  # Actualizar con datos de seguridad
```

## Configuración del Sistema

### Constantes de Seguridad
```cpp
#define WATCHDOG_TIMEOUT 3000        // 3 segundos timeout
#define HEARTBEAT_INTERVAL 1000      // Heartbeat cada segundo
```

### Variables de Estado
```cpp
unsigned long last_command_time = 0;     // Último comando recibido
bool safety_stop_active = false;         // Estado de parada de seguridad
```

## Comportamiento del Sistema

### Operación Normal
1. **Comando recibido** → `last_command_time` actualizado
2. **Watchdog verifica** cada ciclo de loop
3. **Heartbeat enviado** cada segundo con estado normal
4. **Motores operan** según comandos recibidos

### Detección de Desconexión
1. **Sin comandos** por más de 3 segundos
2. **Watchdog activa** parada de emergencia automática
3. **Motores detenidos** inmediatamente (PWM=0, STOP+BRAKE)
4. **Alert enviada**: "WATCHDOG_TIMEOUT_SAFETY_STOP"
5. **Estado persistente**: `safety_stop_active = true`

### Recuperación
1. **Comando recibido** → Watchdog resetea automáticamente
2. **Estado normal** restaurado
3. **Alert enviada**: "SAFETY_STOP_DEACTIVATED"
4. **Operación normal** reanudada

## Ventajas del Sistema

### ✅ **Seguridad Automática**
- Protección sin intervención manual
- Detección inmediata de pérdida de comunicación
- Parada segura garantizada

### ✅ **Recuperación Inteligente**
- Reseteo automático al restaurar comunicación
- Sin necesidad de reiniciar Arduino
- Estado persistente durante desconexión

### ✅ **Monitoreo Completo**
- Telemetría de estado de seguridad
- Comandos de diagnóstico
- Heartbeat con información de estado

### ✅ **Compatibilidad Total**
- Funciona con todos los modos (manual/PID)
- No interfiere con operación normal
- Mantiene funcionalidad existente

## Casos de Uso

### Escenario 1: Pérdida de Bluetooth
- Bluetooth se desconecta
- 3 segundos sin comandos
- Robot se detiene automáticamente
- Al reconectar, sistema se reactiva

### Escenario 2: Fallo de Interfaz Python
- Interfaz se cierra inesperadamente
- Watchdog detecta falta de comandos
- Robot entra en modo seguro
- Al reiniciar interfaz, operación normal

### Escenario 3: Pérdida de Alcance
- Robot sale del rango Bluetooth
- Comunicación se pierde
- Parada automática activada
- Robot permanece seguro hasta reconexión

## Estado del Proyecto

- ✅ **Sistema watchdog implementado** con timeout de 3 segundos
- ✅ **Parada de emergencia automática** sin intervención manual
- ✅ **Telemetría de seguridad** en tiempo real
- ✅ **Comandos de diagnóstico** para monitoreo
- ✅ **Interfaz Python actualizada** con indicadores visuales
- ✅ **Recuperación automática** al restaurar comunicación
- ✅ **Compatibilidad completa** con sistemas existentes

## Próximos Pasos

1. **Pruebas de desconexión** simulando pérdida de comunicación
2. **Ajuste de timeout** si se requiere mayor/menor sensibilidad
3. **Validación en hardware** con motores ZS-X11H reales
4. **Documentación de procedimientos** de emergencia
