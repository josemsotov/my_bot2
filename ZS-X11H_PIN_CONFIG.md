# Configuración de Pines ZS-X11H - Robot Diferencial

## Asignación de Pines Arduino Uno

### Motor Izquierdo (LH - Left Hand)
- **PWM_LH**: Pin 9 - Control de velocidad (PWM_THROTTLE)
- **DIR_LH**: Pin 7 - Dirección del motor (HIGH/LOW)
- **BRAKE_LH**: Pin 12 - Freno del motor
- **STOP_LH**: Pin 8 - Parada del motor

### Motor Derecho (RH - Right Hand)
- **PWM_RH**: Pin 6 - Control de velocidad (PWM_THROTTLE)
- **DIR_RH**: Pin 10 - Dirección del motor (HIGH/LOW)
- **BRAKE_RH**: Pin 13 - Freno del motor
- **STOP_RH**: Pin 11 - Parada del motor

### Comunicación Bluetooth (HC-05)
- **RX**: Pin 4 - Recepción de datos
- **TX**: Pin 5 - Transmisión de datos

### Hall Sensors (Encoders)
- **Hall LH**: Pin 2 - Interrupción INT0 para motor izquierdo
- **Hall RH**: Pin 3 - Interrupción INT1 para motor derecho

## Lógica de Control ZS-X11H

### Diferencias vs H-Bridge
- **Un solo pin de dirección** por motor (no FWD/REV separados)
- **Pines BRAKE y STOP separados** con funciones distintas
- **Control**: STOP + BRAKE + DIRECTION + PWM_THROTTLE

### Estados de Control

#### Movimiento Forward
```cpp
digitalWrite(STOP_LH, LOW);   // Permitir movimiento
digitalWrite(STOP_RH, LOW);   
digitalWrite(BRAKE_LH, LOW);  // Liberar freno
digitalWrite(BRAKE_RH, LOW);  
digitalWrite(DIR_LH, HIGH);   // Dirección adelante
digitalWrite(DIR_RH, HIGH);   
analogWrite(PWM_LH, speed);   // Velocidad
analogWrite(PWM_RH, speed);   
```

#### Movimiento Backward
```cpp
digitalWrite(STOP_LH, LOW);   
digitalWrite(STOP_RH, LOW);   
digitalWrite(BRAKE_LH, LOW);  
digitalWrite(BRAKE_RH, LOW);  
digitalWrite(DIR_LH, LOW);    // Dirección atrás
digitalWrite(DIR_RH, LOW);    
analogWrite(PWM_LH, speed);   
analogWrite(PWM_RH, speed);   
```

#### Giro Izquierda (Diferencial)
```cpp
digitalWrite(STOP_LH, LOW);   
digitalWrite(STOP_RH, LOW);   
digitalWrite(BRAKE_LH, LOW);  
digitalWrite(BRAKE_RH, LOW);  
digitalWrite(DIR_LH, HIGH);   
digitalWrite(DIR_RH, HIGH);   
analogWrite(PWM_LH, 0);       // Motor izquierdo parado
analogWrite(PWM_RH, speed);   // Motor derecho avanza
```

#### Giro Derecha (Diferencial)
```cpp
digitalWrite(STOP_LH, LOW);   
digitalWrite(STOP_RH, LOW);   
digitalWrite(BRAKE_LH, LOW);  
digitalWrite(BRAKE_RH, LOW);  
digitalWrite(DIR_LH, HIGH);   
digitalWrite(DIR_RH, HIGH);   
analogWrite(PWM_LH, speed);   // Motor izquierdo avanza
analogWrite(PWM_RH, 0);       // Motor derecho parado
```

#### Parada de Emergencia
```cpp
digitalWrite(STOP_LH, HIGH);  // Activar STOP (prioridad máxima)
digitalWrite(STOP_RH, HIGH);  
digitalWrite(BRAKE_LH, HIGH); // Activar BRAKE (doble seguridad)
digitalWrite(BRAKE_RH, HIGH); 
analogWrite(PWM_LH, 0);       // PWM a cero
analogWrite(PWM_RH, 0);       
```

## Ventajas de esta Configuración

1. **Pines 2,3 libres** para Hall Sensors con interrupciones
2. **Control completo ZS-X11H** con STOP y BRAKE independientes
3. **Movimiento diferencial** implementado correctamente
4. **Doble seguridad** en parada (STOP + BRAKE)
5. **Compatibilidad** con rampa de aceleración suave

## Comandos de Interface

- **W**: FORWARD (ambos motores adelante)
- **S**: BACKWARD (ambos motores atrás)
- **A**: LEFT (motor derecho avanza, izquierdo para)
- **D**: RIGHT (motor izquierdo avanza, derecho para)
- **SPACE**: STOP (parada de emergencia)

## Telemetría

La interface muestra:
- PWM_LH: Velocidad motor izquierdo (0-255)
- PWM_RH: Velocidad motor derecho (0-255)
- Comportamiento diferencial visible en gráficos separados
