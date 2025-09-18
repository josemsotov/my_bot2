#include <Arduino.h>

// --- Pines para Nuevos Drivers de Motor ---
// Motor Izquierdo (LH)
#define ENABLE_LH 8     // ENABLE - Habilitar motor izquierdo (Cable blanco)
#define DIR_LH 7        // DIRECTION - Dirección motor izquierdo (Cable amarillo)
#define SPEED_LH 9      // SPEED - Señal analógica velocidad motor izquierdo (Cable azul - emula potenciómetro 10K)
#define TACHO_LH 2      // TACÓMETRO - Sensores Hall motor izquierdo (Cable verde, INT0)

// Motor Derecho (RH) 
#define ENABLE_RH 11    // ENABLE - Habilitar motor derecho (Cable blanco)
#define DIR_RH 10       // DIRECTION - Dirección motor derecho (Cable amarillo)
#define SPEED_RH 6      // SPEED - Señal analógica velocidad motor derecho (Cable azul - emula potenciómetro 10K)
#define TACHO_RH 3      // TACÓMETRO - Sensores Hall motor derecho (Cable verde, INT1)

// --- Constantes para cálculo de velocidad ---
#define WHEEL_DIAMETER 0.22     // Diámetro rueda en metros (22 cm)
#define WHEEL_CIRCUMFERENCE (PI * WHEEL_DIAMETER)  // Circunferencia = π × 0.22 = 0.6911 m
#define PULSES_PER_REV 90       // 90 pulsos por revolución (encoder actualizado)

// --- Variables para Tacómetros y PID ---
volatile unsigned long pulses_lh = 0;    // Contador pulsos motor izquierdo
volatile unsigned long pulses_rh = 0;    // Contador pulsos motor derecho
volatile float tic_lh, tac_lh = 0.0;     // Variables tiempo entre pulsos LH
volatile float tic_rh, tac_rh = 0.0;     // Variables tiempo entre pulsos RH
volatile float feedback_lh = 0.0;        // Feedback instantáneo motor izquierdo
volatile float feedback_rh = 0.0;        // Feedback instantáneo motor derecho
float rpm_lh = 0.0;                      // RPM motor izquierdo
float rpm_rh = 0.0;                      // RPM motor derecho
float kmh_lh = 0.0;                      // Velocidad km/h motor izquierdo
float kmh_rh = 0.0;                      // Velocidad km/h motor derecho
unsigned long last_speed_calc = 0;      // Última actualización de velocidad

// --- Variables PID para motor izquierdo ---
float target_lh = 0.0;                   // Target velocidad motor izquierdo
float error_lh = 0.0, prevErr_lh = 0.0, errSum_lh = 0.0;
float P_lh = 0.0, I_lh = 0.0, D_lh = 0.0, pid_lh = 0.0;

// --- Variables PID para motor derecho ---
float target_rh = 0.0;                   // Target velocidad motor derecho  
float error_rh = 0.0, prevErr_rh = 0.0, errSum_rh = 0.0;
float P_rh = 0.0, I_rh = 0.0, D_rh = 0.0, pid_rh = 0.0;

// --- Constantes PID (ajustables) ---
float kp = 0.15, ki = 0.7, kd = 0.001;   // Constantes PID
float maxSum = 50.0;                      // Límite integrador
float fb_min = 104.0, fb_max = 46.0;     // Rango mapeo feedback (ms)
float trgt_min = 12.0, trgt_max = 25.0;  // Rango target (velocidad analógica equivalente)

// --- Variables de tiempo para PID ---
float now, prvTime = 0.0, dt = 0.0;      // Variables tiempo PID
bool pid_enabled = false;                 // Control PID activo/inactivo
bool open_loop_mode = true;               // true = Lazo Abierto, false = Lazo Cerrado (PID)

// --- Variables de inversión de dirección ---
bool invert_dir_lh = false;               // Invertir dirección motor izquierdo
bool invert_dir_rh = false;               // Invertir dirección motor derecho

// --- Variables ---
unsigned long last_data_time = 0;
int current_speed_lh = 0;       // Velocidad analógica actual motor izquierdo (0-255)
int current_speed_rh = 0;       // Velocidad analógica actual motor derecho (0-255)

// --- Variables para rampa de aceleración ---
int target_speed_lh = 0;        // Velocidad objetivo motor izquierdo
int target_speed_rh = 0;        // Velocidad objetivo motor derecho
unsigned long last_ramp_time = 0;
bool ramp_active = false;
#define RAMP_STEP 2      // Incremento por paso (cambiado de 5 a 2)
#define RAMP_DELAY 50    // ms entre pasos

// --- Funciones de interrupción para Tacómetros (3 sensores hall por motor) ---
void tachoInterruptLH() {
  pulses_lh++;
  tic_lh = millis();
  feedback_lh = tic_lh - tac_lh;  
  tac_lh = tic_lh;
  // Mapear tiempo entre pulsos a valor equivalente para PID
  feedback_lh = map(feedback_lh, fb_min, fb_max, trgt_min, trgt_max);
}

void tachoInterruptRH() {
  pulses_rh++;
  tic_rh = millis();
  feedback_rh = tic_rh - tac_rh;
  tac_rh = tic_rh;
  // Mapear tiempo entre pulsos a valor equivalente para PID
  feedback_rh = map(feedback_rh, fb_min, fb_max, trgt_min, trgt_max);
}

// --- Función PID para motor izquierdo ---
float calculatePID_LH() {
  if (!pid_enabled) return target_lh; // Si PID deshabilitado, usar target directo
  
  noInterrupts();  
  error_lh = target_lh - feedback_lh;  
  interrupts();
  
  P_lh = kp * error_lh;
  I_lh = ki * (errSum_lh = errSum_lh + (error_lh * dt)); 
  errSum_lh = constrain(errSum_lh, -maxSum, maxSum);
  D_lh = kd * (error_lh - prevErr_lh) / dt;  
  prevErr_lh = error_lh;
  
  pid_lh = P_lh + I_lh + D_lh;
  return constrain(pid_lh, 0, 255); // Límites PWM
}

// --- Función PID para motor derecho ---
float calculatePID_RH() {
  if (!pid_enabled) return target_rh; // Si PID deshabilitado, usar target directo
  
  noInterrupts();  
  error_rh = target_rh - feedback_rh;  
  interrupts();
  
  P_rh = kp * error_rh;
  I_rh = ki * (errSum_rh = errSum_rh + (error_rh * dt)); 
  errSum_rh = constrain(errSum_rh, -maxSum, maxSum);
  D_rh = kd * (error_rh - prevErr_rh) / dt;  
  prevErr_rh = error_rh;
  
  pid_rh = P_rh + I_rh + D_rh;
  return constrain(pid_rh, 0, 255); // Límites PWM
}
// --- Función para calcular velocidades (mantenida para telemetría) ---
void calculateSpeeds() {
  unsigned long current_time = millis();
  unsigned long time_diff = current_time - last_speed_calc;
  
  if (time_diff >= 100) { // Actualizar cada 100ms
    // Calcular RPM basado en pulsos en el último período
    static unsigned long prev_pulses_lh = 0;
    static unsigned long prev_pulses_rh = 0;
    
    unsigned long delta_pulses_lh = pulses_lh - prev_pulses_lh;
    unsigned long delta_pulses_rh = pulses_rh - prev_pulses_rh;
    
    // RPM = (delta_pulsos / pulsos_por_rev) * (60000ms / tiempo_ms)
    rpm_lh = (float)(delta_pulses_lh * 60000) / (PULSES_PER_REV * time_diff);
    rpm_rh = (float)(delta_pulses_rh * 60000) / (PULSES_PER_REV * time_diff);
    
    // Convertir RPM a km/h: (RPM * circunferencia_m * 60min) / 1000m
    kmh_lh = (rpm_lh * WHEEL_CIRCUMFERENCE * 60) / 1000;
    kmh_rh = (rpm_rh * WHEEL_CIRCUMFERENCE * 60) / 1000;
    
    // Si no hay actividad reciente, velocidad = 0
    if (current_time - millis() > 500) { // Timeout para considerar motor parado
      rpm_lh = 0.0;
      kmh_lh = 0.0;
      feedback_lh = 0.0; // Reset feedback para PID
    }
    if (current_time - millis() > 500) {
      rpm_rh = 0.0;
      kmh_rh = 0.0;
      feedback_rh = 0.0; // Reset feedback para PID
    }
    
    prev_pulses_lh = pulses_lh;
    prev_pulses_rh = pulses_rh;
    last_speed_calc = current_time;
  }
}

// --- Funciones auxiliares para manejo de dirección con inversión ---
void setDirection(bool is_forward) {
  // Calcular dirección real considerando inversión
  bool dir_lh_actual = is_forward;
  bool dir_rh_actual = !is_forward;  // Robot diferencial: RH opuesto a LH
  
  // Aplicar inversión si está habilitada
  if (invert_dir_lh) dir_lh_actual = !dir_lh_actual;
  if (invert_dir_rh) dir_rh_actual = !dir_rh_actual;
  
  // Escribir direcciones a los pines
  digitalWrite(DIR_LH, dir_lh_actual ? HIGH : LOW);
  digitalWrite(DIR_RH, dir_rh_actual ? HIGH : LOW);
}

void setDirectionForTurn(char turn_direction) {
  bool dir_lh_actual, dir_rh_actual;
  
  if (turn_direction == 'L') {
    // Giro izquierda: LH para (dirección no importa), RH hacia adelante
    dir_lh_actual = true;   // No importa porque LH será 0
    dir_rh_actual = false;  // RH hacia adelante para robot diferencial
  } else {
    // Giro derecha: LH hacia adelante, RH para (dirección no importa)
    dir_lh_actual = true;   // LH hacia adelante para robot diferencial
    dir_rh_actual = false;  // No importa porque RH será 0
  }
  
  // Aplicar inversión si está habilitada
  if (invert_dir_lh) dir_lh_actual = !dir_lh_actual;
  if (invert_dir_rh) dir_rh_actual = !dir_rh_actual;
  
  // Escribir direcciones a los pines
  digitalWrite(DIR_LH, dir_lh_actual ? HIGH : LOW);
  digitalWrite(DIR_RH, dir_rh_actual ? HIGH : LOW);
}

void stopMotors() {
  // DETENER motores: ENABLE=LOW y SPEED=0
  digitalWrite(ENABLE_LH, LOW);   // Deshabilitar motor izquierdo
  digitalWrite(ENABLE_RH, LOW);   // Deshabilitar motor derecho
  
  // Velocidad a 0 (sin movimiento)
  analogWrite(SPEED_LH, 0);
  analogWrite(SPEED_RH, 0);
  
  // Dirección neutral (puede ser cualquiera cuando SPEED=0)
  digitalWrite(DIR_LH, LOW);
  digitalWrite(DIR_RH, LOW);
  
  // Reset variables de velocidad y PID
  current_speed_lh = 0;
  current_speed_rh = 0;
  target_speed_lh = 0;
  target_speed_rh = 0;
  target_lh = 0.0;
  target_rh = 0.0;
  
  // Reset acumuladores PID
  errSum_lh = 0.0;
  errSum_rh = 0.0;
  prevErr_lh = 0.0;
  prevErr_rh = 0.0;
  
  ramp_active = false;
  pid_enabled = false;
}

void enableMotors() {
  // HABILITAR motores: ENABLE=HIGH
  digitalWrite(ENABLE_LH, HIGH);   // Habilitar motor izquierdo  
  digitalWrite(ENABLE_RH, HIGH);   // Habilitar motor derecho
}

void emergencyStop() {
  // Parada de emergencia inmediata - Sin rampa ni delays
  digitalWrite(ENABLE_LH, LOW);   // Deshabilitar inmediatamente motor izquierdo
  digitalWrite(ENABLE_RH, LOW);   // Deshabilitar inmediatamente motor derecho
  
  // Velocidad a 0 inmediatamente
  analogWrite(SPEED_LH, 0);
  analogWrite(SPEED_RH, 0);
  
  // Reset completo de variables
  current_speed_lh = 0;
  current_speed_rh = 0;
  target_speed_lh = 0;
  target_speed_rh = 0;
  target_lh = 0.0;
  target_rh = 0.0;
  errSum_lh = 0.0;
  errSum_rh = 0.0;
  prevErr_lh = 0.0;
  prevErr_rh = 0.0;
  ramp_active = false;
  pid_enabled = false;
  
  // Enviar alerta de seguridad via USB
  Serial.println("EMERGENCY_STOP_ACTIVATED");
}

void updateRamp() {
  if (!ramp_active) return;
  
  if (millis() - last_ramp_time >= RAMP_DELAY) {
    last_ramp_time = millis();
    bool ramp_complete = true;
    
    // Actualizar velocidad LH
    if (current_speed_lh < target_speed_lh) {
      current_speed_lh = min(current_speed_lh + RAMP_STEP, target_speed_lh);
      ramp_complete = false;
    } else if (current_speed_lh > target_speed_lh) {
      current_speed_lh = max(current_speed_lh - RAMP_STEP, target_speed_lh);
      ramp_complete = false;
    }
    
    // Actualizar velocidad RH
    if (current_speed_rh < target_speed_rh) {
      current_speed_rh = min(current_speed_rh + RAMP_STEP, target_speed_rh);
      ramp_complete = false;
    } else if (current_speed_rh > target_speed_rh) {
      current_speed_rh = max(current_speed_rh - RAMP_STEP, target_speed_rh);
      ramp_complete = false;
    }
    
    // Nota: PWM se aplica en el loop principal, no aquí
    
    if (ramp_complete) {
      ramp_active = false;
    }
  }
}

void setup() {
  // Configurar pines de nuevos drivers
  pinMode(SPEED_LH, OUTPUT);    // Control velocidad motor izquierdo (PWM)
  pinMode(DIR_LH, OUTPUT);      // Dirección motor izquierdo  
  pinMode(ENABLE_LH, OUTPUT);   // Enable motor izquierdo
  
  pinMode(SPEED_RH, OUTPUT);    // Control velocidad motor derecho (PWM)
  pinMode(DIR_RH, OUTPUT);      // Dirección motor derecho
  pinMode(ENABLE_RH, OUTPUT);   // Enable motor derecho
  
  // Configurar Tacómetros con resistencias pull-up
  pinMode(TACHO_LH, INPUT_PULLUP);  // Tacómetro motor izquierdo (3 hall sensors)
  pinMode(TACHO_RH, INPUT_PULLUP);  // Tacómetro motor derecho (3 hall sensors)
  
  // Configurar interrupciones para Tacómetros
  attachInterrupt(digitalPinToInterrupt(TACHO_LH), tachoInterruptLH, FALLING);
  attachInterrupt(digitalPinToInterrupt(TACHO_RH), tachoInterruptRH, FALLING);
  
  // CRÍTICO: Inicializar PWM a 0 ANTES de habilitar motores
  analogWrite(SPEED_LH, 0);        // PWM motor izquierdo = 0
  analogWrite(SPEED_RH, 0);        // PWM motor derecho = 0
  digitalWrite(DIR_LH, LOW);       // Dirección inicial segura
  digitalWrite(DIR_RH, LOW);       // Dirección inicial segura
  
  // Inicializar variables de velocidad y PID
  last_speed_calc = millis();
  prvTime = millis();
  current_speed_lh = 0;            // Asegurar variables en 0
  current_speed_rh = 0;            // Asegurar variables en 0
  target_speed_lh = 0;
  target_speed_rh = 0;
  
  // Iniciar comunicación USB Serial
  Serial.begin(38400);  // Cambiado a 38400 para coincidir con interfaz
  delay(500);
  
  // Parar motores (estado inicial seguro) - esto ahora habilita motores DESPUÉS de configuración
  stopMotors();
  
  // Mensaje de inicio
  Serial.println("ROBOT_INICIADO");
  Serial.flush();
}

void loop() {
  // Calcular tiempo para PID
  now = millis(); 
  dt = (now - prvTime) / 1000.0; 
  prvTime = now;
  
  // Actualizar rampa de aceleración o aplicar PID
  if (pid_enabled) {
      // Modo PID: calcular y aplicar control automático
      float pid_output_lh = calculatePID_LH();
      float pid_output_rh = calculatePID_RH();
      
      // Aplicar salida PID a los motores
      analogWrite(SPEED_LH, (int)pid_output_lh);
      analogWrite(SPEED_RH, (int)pid_output_rh);
      
      // Actualizar current_speed para telemetría
      current_speed_lh = (int)pid_output_lh;
      current_speed_rh = (int)pid_output_rh;
    } else {
      // Modo rampa tradicional (lazo abierto)
      updateRamp();
      
      // CRÍTICO: Aplicar PWM siempre, incluso cuando la rampa no está activa
      analogWrite(SPEED_LH, current_speed_lh);
      analogWrite(SPEED_RH, current_speed_rh);
    }
  
  // Calcular velocidades desde Tacómetros
  calculateSpeeds();
  
  // Procesar comandos
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    
    // Confirmar recepción sin bloqueo
    Serial.print("RECIBIDO:");
    Serial.println(cmd);

    if (cmd == "PING") {
      Serial.println("READY");
    } else if (cmd == "RESET" || cmd == "DISCONNECT") {
      // Comando especial para limpiar estado y permitir desconexión
      stopMotors();
      pid_enabled = false;
      ramp_active = false;
      target_speed_lh = target_speed_rh = 0;
      current_speed_lh = current_speed_rh = 0;
      target_lh = target_rh = 0.0;
      Serial.println("RESET_OK");
      // Pequeña pausa para procesar desconexión
      delay(50);
    } else if (cmd.startsWith("PID_ON")) {
      // Activar control PID: PID_ON,target_lh,target_rh
      pid_enabled = true;
      if (cmd.indexOf(',') > 0) {
        String params = cmd.substring(7); // Después de "PID_ON,"
        int comma1 = params.indexOf(',');
        if (comma1 > 0) {
          target_lh = params.substring(0, comma1).toFloat();
          target_rh = params.substring(comma1 + 1).toFloat();
        } else {
          target_lh = target_rh = params.toFloat();
        }
      } else {
        target_lh = target_rh = 15.0; // Target por defecto
      }
      
      // Configurar motores para PID con direcciones correctas usando función auxiliar
      setDirection(true);  // Ambos motores hacia adelante para robot diferencial
      
      Serial.println("PID_ACTIVADO");
    } else if (cmd == "PID_OFF") {
      // Desactivar control PID
      pid_enabled = false;
      Serial.println("PID_DESACTIVADO");
    } else if (cmd.startsWith("PID_TUNE")) {
      // Ajustar parámetros PID: PID_TUNE,kp,ki,kd
      String params = cmd.substring(9); // Después de "PID_TUNE,"
      int comma1 = params.indexOf(',');
      int comma2 = params.indexOf(',', comma1 + 1);
      if (comma1 > 0 && comma2 > 0) {
        kp = params.substring(0, comma1).toFloat();
        ki = params.substring(comma1 + 1, comma2).toFloat();
        kd = params.substring(comma2 + 1).toFloat();
        Serial.println("PID_TUNEADO");
      }
    } else if (cmd.startsWith("PID_TARGET")) {
      // Cambiar target PID: PID_TARGET,target_lh,target_rh
      if (pid_enabled) {
        String params = cmd.substring(11); // Después de "PID_TARGET,"
        int comma1 = params.indexOf(',');
        if (comma1 > 0) {
          target_lh = params.substring(0, comma1).toFloat();
          target_rh = params.substring(comma1 + 1).toFloat();
        } else {
          target_lh = target_rh = params.toFloat();
        }
        Serial.println("TARGET_CAMBIADO");
      }
    } else if (cmd == "OPEN_LOOP") {
      // Activar modo lazo abierto
      open_loop_mode = true;
      pid_enabled = false;
      Serial.println("LAZO_ABIERTO_ACTIVADO");
    } else if (cmd == "CLOSED_LOOP") {
      // Activar modo lazo cerrado (requiere targets)
      open_loop_mode = false;
      pid_enabled = true;
      target_lh = target_rh = 15.0; // Target por defecto
      Serial.println("LAZO_CERRADO_ACTIVADO");
    } else if (cmd.startsWith("ANALOG_SPEED")) {
      // Control directo de velocidad analógica: ANALOG_SPEED,lh,rh
      if (open_loop_mode) {
        String params = cmd.substring(13); // Después de "ANALOG_SPEED,"
        int comma1 = params.indexOf(',');
        if (comma1 > 0) {
          int speed_lh = params.substring(0, comma1).toInt();
          int speed_rh = params.substring(comma1 + 1).toInt();
          speed_lh = constrain(speed_lh, 0, 255);
          speed_rh = constrain(speed_rh, 0, 255);
          
          current_speed_lh = speed_lh;
          current_speed_rh = speed_rh;
          analogWrite(SPEED_LH, current_speed_lh);
          analogWrite(SPEED_RH, current_speed_rh);
          Serial.println("VELOCIDAD_ANALOGICA_SET");
        }
      } else {
        Serial.println("ERROR_MODO_CERRADO_ACTIVO");
      }
    } else if (cmd == "FORWARD" || cmd.startsWith("FORWARD,")) {
      // Configurar direcciones para avanzar usando función auxiliar
      enableMotors();              // Motores ya habilitados
      setDirection(true);          // Configurar dirección hacia adelante con inversión
      
      // Manejar FORWARD con velocidad variable y rampa suave
      if (cmd.startsWith("FORWARD,")) {
        int speed_value = cmd.substring(8).toInt();
        if (speed_value >= 0 && speed_value <= 255) {
          target_speed_lh = speed_value; 
          target_speed_rh = speed_value;
        } else {
          target_speed_lh = 200;
          target_speed_rh = 200;
        }
      } else {
        target_speed_lh = 200; 
        target_speed_rh = 200;
      }
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("BACKWARD")) {
      // Configurar direcciones para retroceder usando función auxiliar
      enableMotors();              // Motores ya habilitados
      setDirection(false);         // Configurar dirección hacia atrás con inversión
      
      int speed = 150;
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_speed_lh = speed; 
      target_speed_rh = speed;
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("LEFT")) {
      // Giro izquierda diferencial: motor izquierdo PARA, derecho hacia adelante
      enableMotors();              // Motores ya habilitados
      setDirectionForTurn('L');    // Configurar direcciones para giro izquierda con inversión
      
      int speed = 14;  // PWM fijo para giros
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_speed_lh = 0;       // Motor izquierdo PARADO
      target_speed_rh = speed;   // Motor derecho en movimiento
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("RIGHT")) {
      // Giro derecha diferencial: motor derecho PARA, izquierdo hacia adelante
      enableMotors();              // Motores ya habilitados
      setDirectionForTurn('R');    // Configurar direcciones para giro derecha con inversión
      
      int speed = 14;  // PWM fijo para giros
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_speed_lh = speed;   // Motor izquierdo en movimiento
      target_speed_rh = 0;      // Motor derecho PARADO
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("INVERT")) {
      // Comando para invertir dirección: INVERT,L,1 o INVERT,R,0
      if (cmd.indexOf(',') > 0) {
        String params = cmd.substring(7); // Después de "INVERT,"
        int comma_pos = params.indexOf(',');
        if (comma_pos > 0) {
          char motor = params.charAt(0);  // 'L' o 'R'
          int state = params.substring(comma_pos + 1).toInt();  // 0 o 1
          
          if (motor == 'L') {
            invert_dir_lh = (state == 1);
            Serial.print("INVERT_LH_");
            Serial.println(invert_dir_lh ? "ON" : "OFF");
          } else if (motor == 'R') {
            invert_dir_rh = (state == 1);
            Serial.print("INVERT_RH_");
            Serial.println(invert_dir_rh ? "ON" : "OFF");
          }
        }
      }
    } else if (cmd == "STOP") {
      stopMotors();
    }
  }

  // Enviar telemetría cada 1000ms (reducir aún más la frecuencia)
  if (millis() - last_data_time >= 1000) {
    last_data_time = millis();
    
    // Leer estado actual de los pines ENABLE
    int enable_lh_state = digitalRead(ENABLE_LH);
    int enable_rh_state = digitalRead(ENABLE_RH);
    int dir_lh_state = digitalRead(DIR_LH);
    int dir_rh_state = digitalRead(DIR_RH);
    
    // Construir mensaje completo con velocidades reales, datos PID y estado de pines
    // Formato: DATA,speed_lh,speed_rh,rpm_lh,rpm_rh,kmh_lh,kmh_rh,pulses_lh,pulses_rh,pid_enabled,target_lh,target_rh,feedback_lh,feedback_rh,error_lh,error_rh,enable_lh,enable_rh,dir_lh,dir_rh,open_loop_mode
    String data_msg = "DATA," + String(current_speed_lh) + "," + String(current_speed_rh) + "," +
                      String(rpm_lh, 1) + "," + String(rpm_rh, 1) + "," +
                      String(kmh_lh, 2) + "," + String(kmh_rh, 2) + "," +
                      String(pulses_lh) + "," + String(pulses_rh) + "," +
                      String(pid_enabled ? 1 : 0) + "," +
                      String(target_lh, 1) + "," + String(target_rh, 1) + "," +
                      String(feedback_lh, 2) + "," + String(feedback_rh, 2) + "," +
                      String(error_lh, 2) + "," + String(error_rh, 2) + "," +
                      String(enable_lh_state) + "," + String(enable_rh_state) + "," +
                      String(dir_lh_state) + "," + String(dir_rh_state) + "," +
                      String(open_loop_mode ? 1 : 0);
    
    // Envío sin bloqueo - NO usar flush() ni delay()
    Serial.println(data_msg);
  }
}