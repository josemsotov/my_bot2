#include <Arduino.h>
#include <SoftwareSerial.h>

// --- Comunicación Bluetooth ---
SoftwareSerial btSerial(4, 5); // RX=4, TX=5

// --- Pines para Drivers ZS-X11H (Lógica completa) ---
// Motor Izquierdo (LH)
#define PWM_LH 9        // PWM_THROTTLE - Control velocidad motor izquierdo
#define DIR_LH 7        // DIRECTION - Dirección motor izquierdo (HIGH/LOW)
#define BRAKE_LH 12     // BRAKE - Freno motor izquierdo
#define STOP_LH 8       // STOP - Parada motor izquierdo

// Motor Derecho (RH) 
#define PWM_RH 6        // PWM_THROTTLE - Control velocidad motor derecho
#define DIR_RH 10       // DIRECTION - Dirección motor derecho (HIGH/LOW)
#define BRAKE_RH 13     // BRAKE - Freno motor derecho
#define STOP_RH 11      // STOP - Parada motor derecho

// --- Pines para Hall Sensors (Interrupciones) ---
#define HALL_LH 2       // Hall Sensor motor izquierdo (INT0)
#define HALL_RH 3       // Hall Sensor motor derecho (INT1)

// --- Constantes para cálculo de velocidad ---
#define WHEEL_DIAMETER 0.22     // Diámetro rueda en metros (22 cm)
#define WHEEL_CIRCUMFERENCE (PI * WHEEL_DIAMETER)  // Circunferencia = π × 0.22 = 0.6911 m
#define PULSES_PER_REV 20       // Pulsos por revolución del encoder (ajustar según hardware)

// --- Variables para Hall Sensors y PID ---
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
float trgt_min = 12.0, trgt_max = 25.0;  // Rango target (PWM equivalente)

// --- Variables de tiempo para PID ---
float now, prvTime = 0.0, dt = 0.0;      // Variables tiempo PID
bool pid_enabled = false;                 // Control PID activo/inactivo

// --- Sistema de Seguridad Watchdog ---
unsigned long last_command_time = 0;     // Última vez que se recibió un comando
unsigned long last_heartbeat_time = 0;   // Última vez que se envió heartbeat
bool safety_stop_active = false;         // Estado de parada de seguridad
#define WATCHDOG_TIMEOUT 3000             // Timeout en ms (3 segundos sin comando = STOP)
#define HEARTBEAT_INTERVAL 1000           // Enviar heartbeat cada segundo

// --- Variables ---
unsigned long last_data_time = 0;
int current_pwm_lh = 0;
int current_pwm_rh = 0;

// --- Variables para rampa de aceleración ---
int target_pwm_lh = 0;
int target_pwm_rh = 0;
unsigned long last_ramp_time = 0;
bool ramp_active = false;
#define RAMP_STEP 5      // Incremento por paso
#define RAMP_DELAY 50    // ms entre pasos

// --- Funciones de interrupción para Hall Sensors (método instantáneo para PID) ---
void hallInterruptLH() {
  pulses_lh++;
  tic_lh = millis();
  feedback_lh = tic_lh - tac_lh;  
  tac_lh = tic_lh;
  // Mapear tiempo entre pulsos a valor equivalente PWM para PID
  feedback_lh = map(feedback_lh, fb_min, fb_max, trgt_min, trgt_max);
}

void hallInterruptRH() {
  pulses_rh++;
  tic_rh = millis();
  feedback_rh = tic_rh - tac_rh;
  tac_rh = tic_rh;
  // Mapear tiempo entre pulsos a valor equivalente PWM para PID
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

void stopMotors() {
  // Activar STOP y BRAKE de ambos motores (doble seguridad)
  digitalWrite(STOP_LH, HIGH);
  digitalWrite(STOP_RH, HIGH);
  digitalWrite(BRAKE_LH, HIGH);
  digitalWrite(BRAKE_RH, HIGH);
  
  // PWM a 0 (sin movimiento)
  analogWrite(PWM_LH, 0);
  analogWrite(PWM_RH, 0);
  
  // Dirección neutral (puede ser cualquiera cuando PWM=0)
  digitalWrite(DIR_LH, LOW);
  digitalWrite(DIR_RH, LOW);
  
  // Reset variables PWM y PID
  current_pwm_lh = 0;
  current_pwm_rh = 0;
  target_pwm_lh = 0;
  target_pwm_rh = 0;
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

void emergencyStop() {
  // Parada de emergencia inmediata - Sin rampa ni delays
  digitalWrite(STOP_LH, HIGH);
  digitalWrite(STOP_RH, HIGH);
  digitalWrite(BRAKE_LH, HIGH);
  digitalWrite(BRAKE_RH, HIGH);
  
  // PWM a 0 inmediatamente
  analogWrite(PWM_LH, 0);
  analogWrite(PWM_RH, 0);
  
  // Reset completo de variables
  current_pwm_lh = 0;
  current_pwm_rh = 0;
  target_pwm_lh = 0;
  target_pwm_rh = 0;
  target_lh = 0.0;
  target_rh = 0.0;
  errSum_lh = 0.0;
  errSum_rh = 0.0;
  prevErr_lh = 0.0;
  prevErr_rh = 0.0;
  ramp_active = false;
  pid_enabled = false;
  safety_stop_active = true;
  
  // Enviar alerta de seguridad
  btSerial.println("EMERGENCY_STOP_ACTIVATED");
}

void checkWatchdog() {
  unsigned long current_time = millis();
  
  // Verificar si ha pasado demasiado tiempo sin recibir comandos
  if (current_time - last_command_time > WATCHDOG_TIMEOUT) {
    if (!safety_stop_active) {
      emergencyStop();
      btSerial.println("WATCHDOG_TIMEOUT_SAFETY_STOP");
    }
  } else {
    // Si hay comunicación, desactivar parada de seguridad
    if (safety_stop_active) {
      safety_stop_active = false;
      btSerial.println("SAFETY_STOP_DEACTIVATED");
    }
  }
}

void updateRamp() {
  if (!ramp_active) return;
  
  if (millis() - last_ramp_time >= RAMP_DELAY) {
    last_ramp_time = millis();
    bool ramp_complete = true;
    
    // Actualizar PWM LH
    if (current_pwm_lh < target_pwm_lh) {
      current_pwm_lh = min(current_pwm_lh + RAMP_STEP, target_pwm_lh);
      ramp_complete = false;
    } else if (current_pwm_lh > target_pwm_lh) {
      current_pwm_lh = max(current_pwm_lh - RAMP_STEP, target_pwm_lh);
      ramp_complete = false;
    }
    
    // Actualizar PWM RH
    if (current_pwm_rh < target_pwm_rh) {
      current_pwm_rh = min(current_pwm_rh + RAMP_STEP, target_pwm_rh);
      ramp_complete = false;
    } else if (current_pwm_rh > target_pwm_rh) {
      current_pwm_rh = max(current_pwm_rh - RAMP_STEP, target_pwm_rh);
      ramp_complete = false;
    }
    
    // Aplicar PWM actual a los motores
    analogWrite(PWM_LH, current_pwm_lh);
    analogWrite(PWM_RH, current_pwm_rh);
    
    if (ramp_complete) {
      ramp_active = false;
    }
  }
}

void setup() {
  // Configurar pines de drivers ZS-X11H
  pinMode(PWM_LH, OUTPUT);    // PWM motor izquierdo
  pinMode(DIR_LH, OUTPUT);    // Dirección motor izquierdo  
  pinMode(BRAKE_LH, OUTPUT);  // Freno motor izquierdo
  pinMode(STOP_LH, OUTPUT);   // Stop motor izquierdo
  
  pinMode(PWM_RH, OUTPUT);    // PWM motor derecho
  pinMode(DIR_RH, OUTPUT);    // Dirección motor derecho
  pinMode(BRAKE_RH, OUTPUT);  // Freno motor derecho
  pinMode(STOP_RH, OUTPUT);   // Stop motor derecho
  
  // Configurar Hall Sensors con resistencias pull-up
  pinMode(HALL_LH, INPUT_PULLUP);  // Hall sensor motor izquierdo
  pinMode(HALL_RH, INPUT_PULLUP);  // Hall sensor motor derecho
  
  // Configurar interrupciones para Hall Sensors
  attachInterrupt(digitalPinToInterrupt(HALL_LH), hallInterruptLH, FALLING);
  attachInterrupt(digitalPinToInterrupt(HALL_RH), hallInterruptRH, FALLING);
  
  // Inicializar variables de velocidad y PID
  last_speed_calc = millis();
  prvTime = millis();
  
  // Inicializar sistema de seguridad
  last_command_time = millis();
  last_heartbeat_time = millis();
  safety_stop_active = false;
  
  // Iniciar Bluetooth
  btSerial.begin(38400);
  delay(500);
  
  // Parar motores (estado inicial seguro)
  stopMotors();
  
  // Mensaje de inicio
  btSerial.println("ROBOT_INICIADO");
  btSerial.flush();
}

void loop() {
  // Verificar sistema de seguridad watchdog
  checkWatchdog();
  
  // Calcular tiempo para PID
  now = millis(); 
  dt = (now - prvTime) / 1000.0; 
  prvTime = now;
  
  // Solo procesar control si no hay parada de seguridad activa
  if (!safety_stop_active) {
    // Actualizar rampa de aceleración o aplicar PID
    if (pid_enabled) {
      // Modo PID: calcular y aplicar control automático
      float pid_output_lh = calculatePID_LH();
      float pid_output_rh = calculatePID_RH();
      
      // Aplicar salida PID a los motores
      analogWrite(PWM_LH, (int)pid_output_lh);
      analogWrite(PWM_RH, (int)pid_output_rh);
      
      // Actualizar current_pwm para telemetría
      current_pwm_lh = (int)pid_output_lh;
      current_pwm_rh = (int)pid_output_rh;
    } else {
      // Modo rampa tradicional (lazo abierto)
      updateRamp();
    }
  }
  
  // Calcular velocidades desde Hall Sensors
  calculateSpeeds();
  
  // Enviar mensaje de vida cada segundo
  if (millis() - last_heartbeat_time >= HEARTBEAT_INTERVAL) {
    last_heartbeat_time = millis();
    String heartbeat_msg = "HEARTBEAT";
    if (safety_stop_active) {
      heartbeat_msg += "_SAFETY_STOP_ACTIVE";
    }
    btSerial.println(heartbeat_msg);
    btSerial.flush();
  }

  // Procesar comandos
  if (btSerial.available() > 0) {
    String cmd = btSerial.readStringUntil('\n');
    cmd.trim();
    
    // Actualizar timestamp de seguridad - Cualquier comando recibido resetea el watchdog
    last_command_time = millis();
    
    // Confirmar recepción
    btSerial.print("RECIBIDO:");
    btSerial.println(cmd);
    btSerial.flush();

    if (cmd == "PING") {
      btSerial.println("READY");
    } else if (cmd == "WATCHDOG_STATUS") {
      // Comando para verificar estado del sistema de seguridad
      unsigned long time_since_last_cmd = millis() - last_command_time;
      String status_msg = "WATCHDOG_TIME:" + String(time_since_last_cmd) + "ms";
      if (safety_stop_active) {
        status_msg += "_SAFETY_ACTIVE";
      } else {
        status_msg += "_NORMAL";
      }
      btSerial.println(status_msg);
    } else if (cmd == "RESET_SAFETY") {
      // Comando para resetear manualmente el sistema de seguridad
      safety_stop_active = false;
      last_command_time = millis();
      btSerial.println("SAFETY_RESET_OK");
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
      
      // Configurar motores para PID
      digitalWrite(STOP_LH, LOW);
      digitalWrite(STOP_RH, LOW);
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(DIR_LH, HIGH);
      digitalWrite(DIR_RH, HIGH);
      
      btSerial.println("PID_ACTIVADO");
    } else if (cmd == "PID_OFF") {
      // Desactivar control PID
      pid_enabled = false;
      btSerial.println("PID_DESACTIVADO");
    } else if (cmd.startsWith("PID_TUNE")) {
      // Ajustar parámetros PID: PID_TUNE,kp,ki,kd
      String params = cmd.substring(9); // Después de "PID_TUNE,"
      int comma1 = params.indexOf(',');
      int comma2 = params.indexOf(',', comma1 + 1);
      if (comma1 > 0 && comma2 > 0) {
        kp = params.substring(0, comma1).toFloat();
        ki = params.substring(comma1 + 1, comma2).toFloat();
        kd = params.substring(comma2 + 1).toFloat();
        btSerial.println("PID_TUNEADO");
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
        btSerial.println("TARGET_CAMBIADO");
      }
    } else if (cmd == "FORWARD" || cmd.startsWith("FORWARD,")) {
      // Configurar direcciones para avanzar (ZS-X11H)
      digitalWrite(STOP_LH, LOW);   // Desactivar STOP
      digitalWrite(STOP_RH, LOW);   // Desactivar STOP
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(DIR_LH, HIGH);  // Dirección hacia adelante
      digitalWrite(DIR_RH, HIGH);  // Dirección hacia adelante
      
      // Manejar FORWARD con PWM variable y rampa suave
      if (cmd.startsWith("FORWARD,")) {
        int pwm_value = cmd.substring(8).toInt();
        if (pwm_value >= 0 && pwm_value <= 255) {
          target_pwm_lh = pwm_value; 
          target_pwm_rh = pwm_value;
        } else {
          target_pwm_lh = 200;
          target_pwm_rh = 200;
        }
      } else {
        target_pwm_lh = 200; 
        target_pwm_rh = 200;
      }
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("BACKWARD")) {
      // Configurar direcciones para retroceder (ZS-X11H)
      digitalWrite(STOP_LH, LOW);   // Desactivar STOP
      digitalWrite(STOP_RH, LOW);   // Desactivar STOP
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(DIR_LH, LOW);   // Dirección hacia atrás
      digitalWrite(DIR_RH, LOW);   // Dirección hacia atrás
      
      int speed = 150;
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_pwm_lh = speed; 
      target_pwm_rh = speed;
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("LEFT")) {
      // Giro izquierda: motor izquierdo para, derecho avanza (ZS-X11H)
      digitalWrite(STOP_LH, LOW);   // Desactivar STOP
      digitalWrite(STOP_RH, LOW);   // Desactivar STOP
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(DIR_LH, HIGH);
      digitalWrite(DIR_RH, HIGH);
      
      int speed = 150;
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_pwm_lh = 0;       // Motor izquierdo parado
      target_pwm_rh = speed;   // Motor derecho avanza
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("RIGHT")) {
      // Giro derecha: motor derecho para, izquierdo avanza (ZS-X11H)
      digitalWrite(STOP_LH, LOW);   // Desactivar STOP
      digitalWrite(STOP_RH, LOW);   // Desactivar STOP
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(DIR_LH, HIGH);
      digitalWrite(DIR_RH, HIGH);
      
      int speed = 150;
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_pwm_lh = speed;   // Motor izquierdo avanza
      target_pwm_rh = 0;       // Motor derecho parado
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd == "STOP") {
      stopMotors();
    }
  }

  // Enviar telemetría cada 500ms (reducir frecuencia para mayor estabilidad)
  if (millis() - last_data_time >= 500) {
    last_data_time = millis();
    
    // Construir mensaje completo con velocidades reales, datos PID y estado de seguridad
    // Formato: DATA,pwm_lh,pwm_rh,rpm_lh,rpm_rh,kmh_lh,kmh_rh,pulses_lh,pulses_rh,pid_enabled,target_lh,target_rh,feedback_lh,feedback_rh,error_lh,error_rh,safety_stop
    String data_msg = "DATA," + String(current_pwm_lh) + "," + String(current_pwm_rh) + "," +
                      String(rpm_lh, 1) + "," + String(rpm_rh, 1) + "," +
                      String(kmh_lh, 2) + "," + String(kmh_rh, 2) + "," +
                      String(pulses_lh) + "," + String(pulses_rh) + "," +
                      String(pid_enabled ? 1 : 0) + "," +
                      String(target_lh, 1) + "," + String(target_rh, 1) + "," +
                      String(feedback_lh, 2) + "," + String(feedback_rh, 2) + "," +
                      String(error_lh, 2) + "," + String(error_rh, 2) + "," +
                      String(safety_stop_active ? 1 : 0);
    btSerial.println(data_msg);
    btSerial.flush(); // Asegurar envío inmediato
    delay(10); // Pequeña pausa para estabilidad
  }
}