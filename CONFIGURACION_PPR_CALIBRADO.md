# 🎯 CONFIGURACIÓN PPR CALIBRADO

## ✅ **RESULTADOS DE CALIBRACIÓN**

**Fecha**: 18 Septiembre 2025  
**Motor**: Motor Derecho  
**Resultado**: **52 pulsos por revolución**

### 📊 **VALORES ACTUALIZADOS EN EL SISTEMA**

```cpp
// ROBOT_CONFIG.H - Valores calibrados
#define PULSES_PER_REV 52               // 52 PPR (CALIBRADO con opto encoder)
#define DISTANCE_PER_PULSE_M 0.012083   // metros por pulso
```

### 🔧 **FACTORES DE CONVERSIÓN JOSH NEWANS**

```cpp
#define ENCODER_SCALE_FACTOR 161.23     // 8384/52 (Josh encoder / tu encoder)
#define ODOMETRY_SCALE_FACTOR 211.78    // Overall odometry scaling
```

### 📐 **CÁLCULOS**

- **Diámetro rueda**: 20 cm (0.20 m)
- **Circunferencia**: 0.6283 m (π × 0.20)
- **PPR calibrado**: 52 pulsos
- **Distancia por pulso**: 0.6283 ÷ 52 = **0.012083 m** (1.2 cm por pulso)

### 🎛️ **COMANDOS PARA CONFIGURAR PPR**

```
P 52    # Establecer PPR a 52 (se guarda en EEPROM)
G       # Verificar PPR actual
```

### 🔍 **VALIDACIÓN**

1. **Comando D**: Verificar que los sensores están funcionando
2. **Comando P 52**: Establecer el PPR calibrado
3. **Comando G**: Confirmar que se guardó correctamente

## 🎯 **PRÓXIMOS PASOS**

1. ✅ PPR calibrado: 52
2. ✅ Firmware actualizado
3. ✅ EEPROM configurado
4. 🔄 **Probar odometría** con valores reales
5. 🔄 **Ajustar PID** si es necesario

---

**Nota**: Este valor de 52 PPR es específico para tu motor y debe mantenerse para garantizar precisión en la odometría.