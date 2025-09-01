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

// --- Variables para Hall Sensors ---
volatile unsigned long pulses_lh = 0;    // Contador pulsos motor izquierdo
volatile unsigned long pulses_rh = 0;    // Contador pulsos motor derecho
unsigned long last_pulse_time_lh = 0;    // Tiempo último pulso LH
unsigned long last_pulse_time_rh = 0;    // Tiempo último pulso RH
float rpm_lh = 0.0;                      // RPM motor izquierdo
float rpm_rh = 0.0;                      // RPM motor derecho
float kmh_lh = 0.0;                      // Velocidad km/h motor izquierdo
float kmh_rh = 0.0;                      // Velocidad km/h motor derecho
unsigned long last_speed_calc = 0;      // Última actualización de velocidad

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

// --- Funciones de interrupción para Hall Sensors ---
void hallInterruptLH() {
  pulses_lh++;
  last_pulse_time_lh = millis();
}

void hallInterruptRH() {
  pulses_rh++;
  last_pulse_time_rh = millis();
}

// --- Función para calcular velocidades ---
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
    if (current_time - last_pulse_time_lh > 500) {
      rpm_lh = 0.0;
      kmh_lh = 0.0;
    }
    if (current_time - last_pulse_time_rh > 500) {
      rpm_rh = 0.0;
      kmh_rh = 0.0;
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
  
  // Reset variables
  current_pwm_lh = 0;
  current_pwm_rh = 0;
  target_pwm_lh = 0;
  target_pwm_rh = 0;
  ramp_active = false;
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
  
  // Inicializar variables de velocidad
  last_speed_calc = millis();
  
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
  // Actualizar rampa de aceleración
  updateRamp();
  
  // Calcular velocidades desde Hall Sensors
  calculateSpeeds();
  
  // Enviar mensaje de vida cada segundo
  static unsigned long last_heartbeat = 0;
  if (millis() - last_heartbeat >= 1000) {
    last_heartbeat = millis();
    btSerial.println("HEARTBEAT");
    btSerial.flush();
  }

  // Procesar comandos
  if (btSerial.available() > 0) {
    String cmd = btSerial.readStringUntil('\n');
    cmd.trim();
    
    // Confirmar recepción
    btSerial.print("RECIBIDO:");
    btSerial.println(cmd);
    btSerial.flush();

    if (cmd == "PING") {
      btSerial.println("READY");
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
    
    // Construir mensaje completo con velocidades reales
    // Formato: DATA,pwm_lh,pwm_rh,rpm_lh,rpm_rh,kmh_lh,kmh_rh,pulses_lh,pulses_rh
    String data_msg = "DATA," + String(current_pwm_lh) + "," + String(current_pwm_rh) + "," +
                      String(rpm_lh, 1) + "," + String(rpm_rh, 1) + "," +
                      String(kmh_lh, 2) + "," + String(kmh_rh, 2) + "," +
                      String(pulses_lh) + "," + String(pulses_rh);
    btSerial.println(data_msg);
    btSerial.flush(); // Asegurar envío inmediato
    delay(10); // Pequeña pausa para estabilidad
  }
}