# 🔧 CONFIGURACIÓN DE PULSOS POR REVOLUCIÓN (PPR)

## 📋 DESCRIPCIÓN
Sistema dinámico para ajustar los pulsos por revolución de los encoders en tiempo real, compatible con el protocolo Josh Newans y con persistencia en EEPROM.

## 🎯 CARACTERÍSTICAS PRINCIPALES
- ✅ Configuración dinámica de PPR (1-10000)
- ✅ Persistencia en EEPROM del Arduino
- ✅ Interfaz gráfica intuitiva 
- ✅ Validación de rangos automática
- ✅ Cálculo automático de distancia por pulso
- ✅ Compatible con protocolo Josh Newans

## 🛠️ COMANDOS FIRMWARE

### Configurar PPR
```
P <valor>
```
**Ejemplo:** `P 120` (configura 120 pulsos por revolución)

**Respuesta:** `PPR_SET: 120 pulses/rev, 5.236 mm/pulse`

### Leer PPR Actual
```
G
```
**Respuesta:** `PPR_CURRENT: 90 pulses/rev, 6.981 mm/pulse`

### Validación
- Rango válido: 1-10000 pulsos/revolución
- Valor por defecto: 90 PPR
- Error si fuera de rango: `PPR_ERROR: Value 15000 out of range (1-10000)`

## 💾 PERSISTENCIA EEPROM

### Configuración Automática
- **Dirección EEPROM PPR:** 0-1 (2 bytes)
- **Dirección Magic Number:** 2 (1 byte)
- **Valor Magic:** 0xAB (indica EEPROM inicializada)

### Inicialización
Al encender el Arduino:
1. Verifica si EEPROM está inicializada (magic number)
2. Si no: inicializa con valor por defecto (90 PPR)
3. Si sí: carga valor guardado y valida rango
4. Si valor inválido: usa por defecto

### Mensajes EEPROM
- `EEPROM_INITIALIZED: Default PPR saved` - Primera inicialización
- `EEPROM_READY: Previous configuration found` - Configuración existente
- `EEPROM_SAVED: PPR 120 saved to EEPROM` - Valor guardado
- `EEPROM_LOADED: PPR 120 loaded from EEPROM` - Valor cargado
- `EEPROM_INVALID: Using default PPR 90` - Valor corrupto, usando por defecto

## 🖥️ INTERFAZ GRÁFICA

### Sección "⚙️ CONFIGURACIÓN ENCODER"
- **PPR Actual:** Muestra valor configurado en verde
- **Campo Nuevo PPR:** Entrada para nuevo valor
- **Botón "📤 Aplicar":** Envía comando `P <valor>`
- **Botón "📥 Leer":** Envía comando `G`
- **Botón "🔄 Reset":** Resetea a 90 PPR
- **Info:** Muestra distancia por pulso calculada

### Funciones Python
```python
def set_ppr(self):          # Configurar nuevo PPR
def get_ppr(self):          # Leer PPR actual  
def reset_ppr(self):        # Resetear a 90 PPR
def update_ppr_display(self): # Actualizar interfaz
```

## 📐 CÁLCULOS AUTOMÁTICOS

### Distancia por Pulso
```
distancia_por_pulso = circunferencia_rueda / ppr
```

Con rueda de 20cm (0.628m circunferencia):
- 90 PPR → 6.98 mm/pulso
- 120 PPR → 5.24 mm/pulso
- 180 PPR → 3.49 mm/pulso

### Factores de Conversión Josh Newans
- **Encoder original Josh Newans:** 8384 PPR
- **Factor de conversión:** 8384 / PPR_configurado
- **Ejemplo con 90 PPR:** Factor = 93.16x

## 🔄 FLUJO DE TRABAJO

### Configuración Inicial
1. Conectar Arduino (firmware con EEPROM)
2. Abrir interface_fix.py
3. Conectar a COM12 (o puerto correspondiente)
4. Verificar PPR actual en sección "⚙️ CONFIGURACIÓN ENCODER"

### Cambiar PPR
1. Introducir nuevo valor en campo "Nuevo PPR"
2. Hacer clic en "📤 Aplicar"
3. Verificar respuesta en log: `PPR_SET: <valor> pulses/rev`
4. El valor se guarda automáticamente en EEPROM
5. Valor persiste entre reinicios

### Verificar Configuración
1. Hacer clic en "📥 Leer"
2. Verificar respuesta: `PPR_CURRENT: <valor> pulses/rev`
3. Ver distancia por pulso calculada

## 🚨 CASOS DE ERROR

### Rango Inválido
```
Input: P 15000
Output: PPR_ERROR: Value 15000 out of range (1-10000)
```

### Formato Inválido
Si se introduce texto no numérico en la interfaz:
`❌ PPR debe ser un número entero`

### EEPROM Corrupta
Si el valor en EEPROM está fuera de rango:
`EEPROM_INVALID: Using default PPR 90`

## 📊 VALORES RECOMENDADOS

### Por Tipo de Encoder
- **Encoders simples:** 20-100 PPR
- **Encoders cuadráticos:** 100-1000 PPR  
- **Encoders alta resolución:** 1000-5000 PPR

### Para Robot de 20cm de Rueda
- **Precisión básica:** 90 PPR (6.98 mm/pulso)
- **Precisión media:** 180 PPR (3.49 mm/pulso)
- **Alta precisión:** 360 PPR (1.75 mm/pulso)

## 🧪 PRUEBAS Y VALIDACIÓN

### Test Básico
1. Configurar PPR conocido: `P 100`
2. Leer valor: `G`
3. Verificar persistencia: reiniciar Arduino y leer nuevamente

### Test de Rango
1. Probar valor mínimo: `P 1`
2. Probar valor máximo: `P 10000`
3. Probar valor inválido: `P 15000`

### Test de Interfaz
1. Usar botones de la interfaz gráfica
2. Verificar actualización automática de distancia por pulso
3. Comprobar mensajes en log de comunicación

## 📝 REGISTRO DE CAMBIOS

### Versión 1.0 (Septiembre 2024)
- ✅ Comandos P y G implementados
- ✅ Persistencia EEPROM
- ✅ Interfaz gráfica PPR
- ✅ Validación de rangos
- ✅ Cálculo automático de conversiones
- ✅ Compatibilidad Josh Newans

## 🔗 ARCHIVOS RELACIONADOS
- `src/main.cpp` - Firmware con comandos PPR
- `src/robot_config.h` - Configuración base del robot
- `python/interface_fix.py` - Interfaz gráfica con controles PPR
- `PARAMETROS_CORREGIDOS_JOSH_NEWANS.md` - Análisis de conversiones