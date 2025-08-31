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
}

void setMotor(int pin_pwm, int pin_fwd, int pin_rev, int pin_brake, int pwm_val, bool forward) {
  digitalWrite(pin_brake, LOW);
  if (pwm_val == 0) {
    digitalWrite(pin_fwd, LOW);
    digitalWrite(pin_rev, LOW);
    analogWrite(pin_pwm, 0);
  } else {
    if (forward) {
      digitalWrite(pin_fwd, HIGH);
      digitalWrite(pin_rev, LOW);
    } else {
      digitalWrite(pin_fwd, LOW);
      digitalWrite(pin_rev, HIGH);
    }
    analogWrite(pin_pwm, pwm_val);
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
      // Manejar FORWARD con PWM variable
      if (cmd.startsWith("FORWARD,")) {
        int pwm_value = cmd.substring(8).toInt(); // Extraer PWM después de "FORWARD,"
        if (pwm_value >= 50 && pwm_value <= 255) {
          current_pwm_lh = pwm_value; 
          current_pwm_rh = pwm_value;
        } else {
          current_pwm_lh = 200; // Valor por defecto
          current_pwm_rh = 200;
        }
      } else {
        current_pwm_lh = 200; current_pwm_rh = 200; // FORWARD sin parámetro
      }
      setMotor(PWM_LH, FWD_LH, REV_LH, BRAKE_LH, current_pwm_lh, true);
      setMotor(PWM_RH, FWD_RH, REV_RH, BRAKE_RH, current_pwm_rh, true);
    } else if (cmd == "BACKWARD") {
      current_pwm_lh = 150; current_pwm_rh = 150;
      setMotor(PWM_LH, FWD_LH, REV_LH, BRAKE_LH, current_pwm_lh, false);
      setMotor(PWM_RH, FWD_RH, REV_RH, BRAKE_RH, current_pwm_rh, false);
    } else if (cmd.startsWith("LEFT")) {
      current_pwm_lh = 100; current_pwm_rh = 180;
      setMotor(PWM_LH, FWD_LH, REV_LH, BRAKE_LH, current_pwm_lh, false);
      setMotor(PWM_RH, FWD_RH, REV_RH, BRAKE_RH, current_pwm_rh, true);
    } else if (cmd.startsWith("RIGHT")) {
      current_pwm_lh = 180; current_pwm_rh = 100;
      setMotor(PWM_LH, FWD_LH, REV_LH, BRAKE_LH, current_pwm_lh, true);
      setMotor(PWM_RH, FWD_RH, REV_RH, BRAKE_RH, current_pwm_rh, false);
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