#include <Arduino.h>
#include <SoftwareSerial.h>

// --- Comunicación Bluetooth ---
SoftwareSerial btSerial(4, 5); // RX=4, TX=5

// --- Pines para Motores ---
#define PWM_LH 5
#define PWM_RH 6
#define FWD_LH 7
#define REV_LH 8
#define FWD_RH 9
#define REV_RH 10
#define BRAKE_LH 11
#define BRAKE_RH 12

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

void stopMotors() {
  digitalWrite(BRAKE_LH, HIGH);
  digitalWrite(BRAKE_RH, HIGH);
  analogWrite(PWM_LH, 0);
  analogWrite(PWM_RH, 0);
  digitalWrite(FWD_LH, LOW);
  digitalWrite(REV_LH, LOW);
  digitalWrite(FWD_RH, LOW);
  digitalWrite(REV_RH, LOW);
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
  // Configurar pines
  pinMode(PWM_LH, OUTPUT); pinMode(FWD_LH, OUTPUT); pinMode(REV_LH, OUTPUT); pinMode(BRAKE_LH, OUTPUT);
  pinMode(PWM_RH, OUTPUT); pinMode(FWD_RH, OUTPUT); pinMode(REV_RH, OUTPUT); pinMode(BRAKE_RH, OUTPUT);
  
  // Iniciar Bluetooth
  btSerial.begin(38400);
  delay(500);
  
  // Parar motores
  stopMotors();
  
  // Mensaje de inicio
  btSerial.println("ROBOT_INICIADO");
  btSerial.flush();
}

void loop() {
  // Actualizar rampa de aceleración
  updateRamp();
  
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
      // Configurar dirección FORWARD
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(FWD_LH, HIGH);
      digitalWrite(REV_LH, LOW);
      digitalWrite(FWD_RH, HIGH);
      digitalWrite(REV_RH, LOW);
      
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
      // Configurar dirección BACKWARD
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(FWD_LH, LOW);
      digitalWrite(REV_LH, HIGH);
      digitalWrite(FWD_RH, LOW);
      digitalWrite(REV_RH, HIGH);
      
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
      // Configurar dirección LEFT (LH reversa, RH forward)
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(FWD_LH, LOW);
      digitalWrite(REV_LH, HIGH);
      digitalWrite(FWD_RH, HIGH);
      digitalWrite(REV_RH, LOW);
      
      int speed = 150;
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_pwm_lh = speed / 2; 
      target_pwm_rh = speed;
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd.startsWith("RIGHT")) {
      // Configurar dirección RIGHT (LH forward, RH reversa)
      digitalWrite(BRAKE_LH, LOW);
      digitalWrite(BRAKE_RH, LOW);
      digitalWrite(FWD_LH, HIGH);
      digitalWrite(REV_LH, LOW);
      digitalWrite(FWD_RH, LOW);
      digitalWrite(REV_RH, HIGH);
      
      int speed = 150;
      if (cmd.indexOf(',') > 0) {
        speed = cmd.substring(cmd.indexOf(',') + 1).toInt();
        speed = constrain(speed, 0, 255);
      }
      target_pwm_lh = speed; 
      target_pwm_rh = speed / 2;
      ramp_active = true;
      last_ramp_time = millis();
    } else if (cmd == "STOP") {
      stopMotors();
    }
  }

  // Enviar telemetría cada 300ms
  if (millis() - last_data_time >= 300) {
    last_data_time = millis();
    btSerial.print("DATA,");
    btSerial.print(current_pwm_lh);
    btSerial.print(",");
    btSerial.print(current_pwm_rh);
    btSerial.print(",0,0");
    btSerial.println();
    btSerial.flush(); // Asegurar envío inmediato
  }
}