/*********************************************************************
 *  JOSH NEWANS MOTOR CONTROL - Arduino Firmware
 *  
 *  Based on Josh Newans ros_arduino_bridge architecture
 *  Adapted for existing hardware configuration:
 *  - PWM_LH (Left Motor): Pin 9
 *  - PWM_RH (Right Motor): Pin 6  
 *  - Baudrate: 38400
 *  - No encoders (simplified version)
 *  
 *  Commands supported:
 *  - 'o <PWM1> <PWM2>' : Set raw PWM speeds (-255 to 255)
 *  - 'r' : Reset/stop motors
 *  - 'b' : Get baudrate
 *  - 'p' : Ping test
 *  
 *  Hardware: Arduino Uno + ZS-X11H Motor Driver
 *  Author: Adapted for motor_interface_v4 project
 *********************************************************************/

#include <Arduino.h>
#include <string.h>  // for memset
#include <stdlib.h>  // for atoi
#include <math.h>    // for abs
#include <EEPROM.h>  // for persistent PPR storage
#include "robot_config.h"  // Configuración específica del robot

// Hardware pin definitions (from robot_config.h)
// PWM pins mantienen configuración actual
// BAUDRATE definido en robot_config.h

// Command definitions (Josh Newans style)
#define MOTOR_RAW_PWM  'o'
#define GET_BAUDRATE   'b'
#define RESET_MOTORS   'r'
#define PING           'p'
#define MOTOR_STOP     's'
#define SET_PPR        'P'  // Set Pulses Per Revolution
#define GET_PPR        'G'  // Get current PPR value
#define START_CALIBRATION 'C'  // Start PPR calibration
#define STOP_CALIBRATION  'S'  // Stop PPR calibration
#define GET_CALIBRATION   'R'  // Get calibration Results
#define DIAGNOSTIC_PINS   'D'  // Diagnostic pin reading

// Motor identifiers
#define LEFT  0
#define RIGHT 1

// Auto-stop safety feature
#define AUTO_STOP_INTERVAL 2000  // 2 seconds
unsigned long lastMotorCommand = 0;

// EEPROM addresses for persistent configuration
#define EEPROM_PPR_ADDRESS 0
#define EEPROM_MAGIC_ADDRESS 2
#define EEPROM_MAGIC_VALUE 0xAB  // Magic number to check if EEPROM is initialized

// Command parsing variables
int arg = 0;
int index = 0;
char chr;
char cmd;
char argv1[16];
char argv2[16];
long arg1;
long arg2;

// Function declarations - MUST be at top
void resetCommand();
int runCommand();
void setMotorSpeeds(int leftSpeed, int rightSpeed);
void setMotorSpeed(int motor, int speed);
void sendTelemetry();
void emergencyStop();
void motorTest();
void savePPRToEEPROM(int ppr);
int loadPPRFromEEPROM();
void initializeEEPROM();
void startCalibration();
void stopCalibration();
void checkCalibrationPins();
float calculatePPR();
void diagnosticPins();

// Current motor speeds for tracking
int current_pwm_left = 0;
int current_pwm_right = 0;
bool motors_enabled = false;

// Dynamic configuration variables
int current_pulses_per_rev = PULSES_PER_REV;
float current_distance_per_pulse = DISTANCE_PER_PULSE_M;

// Calibration variables
volatile unsigned long motor_pulse_count = 0;
volatile unsigned long opto_revolution_count = 0;
volatile bool calibration_active = false;
volatile bool last_opto_state = false;
volatile bool last_motor_pulse_state = false;
unsigned long calibration_start_time = 0;

void setup() {
  // Initialize serial communication
  Serial.begin(BAUDRATE);
  delay(500);
  
  // Initialize EEPROM and load saved PPR
  initializeEEPROM();
  current_pulses_per_rev = loadPPRFromEEPROM();
  current_distance_per_pulse = WHEEL_CIRCUMFERENCE_M / current_pulses_per_rev;
  
  // Initialize motor pins
  pinMode(PWM_LH_PIN, OUTPUT);
  pinMode(PWM_RH_PIN, OUTPUT);
  
  // Initialize ZS-X11H control pins
  pinMode(DIR_LH_PIN, OUTPUT);
  pinMode(STOP_LH_PIN, OUTPUT);
  pinMode(BRAKE_LH_PIN, OUTPUT);
  pinMode(DIR_RH_PIN, OUTPUT);
  pinMode(STOP_RH_PIN, OUTPUT);
  pinMode(BRAKE_RH_PIN, OUTPUT);
  
  // Set initial ZS-X11H state: forward direction, not stopped, not braked
  digitalWrite(DIR_LH_PIN, HIGH);    // Left forward
  digitalWrite(STOP_LH_PIN, LOW);    // Left not stopped
  digitalWrite(BRAKE_LH_PIN, LOW);   // Left not braked
  digitalWrite(DIR_RH_PIN, HIGH);    // Right forward
  digitalWrite(STOP_RH_PIN, LOW);    // Right not stopped
  digitalWrite(BRAKE_RH_PIN, LOW);   // Right not braked
  
  // Initialize calibration pins
  pinMode(OPTO_ENCODER_PIN, INPUT_PULLUP);    // Opto encoder input
  pinMode(MOTOR_PULSE_PIN, INPUT_PULLUP);     // Motor pulse input
  
  // Start with motors stopped
  setMotorSpeeds(0, 0);
  motors_enabled = true;
  
  Serial.println("JOSH_NEWANS_MOTOR_CONTROL_READY");
  Serial.print("BAUDRATE: ");
  Serial.println(BAUDRATE);
  Serial.println("Commands: o <PWM1> <PWM2>, r (reset), p (ping), s (stop), P <PPR> (set pulses/rev), G (get PPR), C (start cal), S (stop cal), R (get results), D (diagnostic)");
  Serial.print("Robot Config: Wheel=");
  Serial.print(WHEEL_DIAMETER_M * 100);
  Serial.print("cm, Wheelbase=");
  Serial.print(WHEELBASE_M * 100);
  Serial.print("cm, Encoder=");
  Serial.print(current_pulses_per_rev);
  Serial.println("ppr");
  Serial.println("Calibration: Connect opto encoder to pin 4, motor uses RIGHT Hall sensor (pin 3)");
}

void loop() {
  // Process serial commands
  while (Serial.available() > 0) {
    chr = Serial.read();
    
    // Command terminator (carriage return)
    if (chr == 13 || chr == '\n') {
      if (arg == 1) argv1[index] = '\0';
      else if (arg == 2) argv2[index] = '\0';
      runCommand();
      resetCommand();
    }
    // Space delimiter for arguments
    else if (chr == ' ') {
      if (arg == 0) arg = 1;
      else if (arg == 1) {
        argv1[index] = '\0';
        arg = 2;
        index = 0;
      }
    }
    // Build command and arguments
    else {
      if (arg == 0) {
        cmd = chr;
      }
      else if (arg == 1) {
        argv1[index] = chr;
        index++;
      }
      else if (arg == 2) {
        argv2[index] = chr;
        index++;
      }
    }
  }
  
  // Auto-stop safety check (MEJORADO - solo si motores están en movimiento)
  if (motors_enabled && (current_pwm_left != 0 || current_pwm_right != 0)) {
    if ((millis() - lastMotorCommand) > AUTO_STOP_INTERVAL) {
      setMotorSpeeds(0, 0);
      Serial.println("AUTO_STOP_TRIGGERED");
    }
  }
  
  // Check calibration pins if calibration is active
  if (calibration_active) {
    checkCalibrationPins();
  }
  
  // Send telemetry every 100ms
  static unsigned long last_telemetry = 0;
  if (millis() - last_telemetry > 100) {
    sendTelemetry();
    last_telemetry = millis();
  }
}

void resetCommand() {
  cmd = '\0';
  memset(argv1, 0, sizeof(argv1));
  memset(argv2, 0, sizeof(argv2));
  arg1 = 0;
  arg2 = 0;
  arg = 0;
  index = 0;
}

int runCommand() {
  arg1 = atoi(argv1);
  arg2 = atoi(argv2);
  
  switch(cmd) {
    case GET_BAUDRATE:
      Serial.println(BAUDRATE);
      break;
      
    case PING:
      Serial.println("PONG");
      break;
      
    case RESET_MOTORS:
      setMotorSpeeds(0, 0);
      Serial.println("MOTORS_RESET");
      break;
      
    case MOTOR_STOP:
      setMotorSpeeds(0, 0);
      Serial.println("MOTORS_STOPPED");
      break;
      
    case MOTOR_RAW_PWM:
      // Josh Newans style: o <LEFT_PWM> <RIGHT_PWM>
      lastMotorCommand = millis();
      Serial.print("DEBUG: Comando PWM recibido - L=");
      Serial.print(arg1);
      Serial.print(" R=");
      Serial.println(arg2);
      setMotorSpeeds(arg1, arg2);
      Serial.print("PWM_SET: L=");
      Serial.print(arg1);
      Serial.print(" R=");
      Serial.println(arg2);
      break;
      
    case SET_PPR:
      // Set pulses per revolution: P <pulses>
      if (arg1 >= 1 && arg1 <= 10000) {  // Validation range
        current_pulses_per_rev = arg1;
        current_distance_per_pulse = WHEEL_CIRCUMFERENCE_M / current_pulses_per_rev;
        savePPRToEEPROM(current_pulses_per_rev);  // Save to EEPROM
        Serial.print("PPR_SET: ");
        Serial.print(current_pulses_per_rev);
        Serial.print(" pulses/rev, ");
        Serial.print(current_distance_per_pulse * 1000, 3);
        Serial.println(" mm/pulse");
      } else {
        Serial.print("PPR_ERROR: Value ");
        Serial.print(arg1);
        Serial.println(" out of range (1-10000)");
      }
      break;
      
    case GET_PPR:
      // Get current pulses per revolution
      Serial.print("PPR_CURRENT: ");
      Serial.print(current_pulses_per_rev);
      Serial.print(" pulses/rev, ");
      Serial.print(current_distance_per_pulse * 1000, 3);
      Serial.println(" mm/pulse");
      break;
      
    case START_CALIBRATION:
      // Start PPR calibration
      startCalibration();
      break;
      
    case STOP_CALIBRATION:
      // Stop PPR calibration
      stopCalibration();
      break;
      
    case GET_CALIBRATION:
      // Get calibration results
      if (opto_revolution_count > 0) {
        float calculated_ppr = calculatePPR();
        Serial.print("CALIBRATION_RESULT: ");
        Serial.print(calculated_ppr, 2);
        Serial.print(" PPR (");
        Serial.print(motor_pulse_count);
        Serial.print(" pulses / ");
        Serial.print(opto_revolution_count);
        Serial.println(" revolutions)");
      } else {
        Serial.println("CALIBRATION_ERROR: No revolutions detected");
      }
      break;
      
    case DIAGNOSTIC_PINS:
      // Real-time pin diagnostic
      diagnosticPins();
      break;
      
    default:
      Serial.print("UNKNOWN_COMMAND: ");
      Serial.println(cmd);
      break;
  }
  
  return 0;
}

void setMotorSpeeds(int leftSpeed, int rightSpeed) {
  setMotorSpeed(LEFT, leftSpeed);
  setMotorSpeed(RIGHT, rightSpeed);
}

void setMotorSpeed(int motor, int speed) {
  // Clamp speed to valid PWM range
  if (speed > 255) speed = 255;
  if (speed < -255) speed = -255;
  
  // Extract direction and PWM value
  bool forward = (speed >= 0);
  int pwm_value = abs(speed);
  
  Serial.print("DEBUG setMotorSpeed: motor=");
  Serial.print(motor);
  Serial.print(" speed=");
  Serial.print(speed);
  Serial.print(" pwm_value=");
  Serial.println(pwm_value);
  
  if (motor == LEFT) {
    // Set direction for left motor
    digitalWrite(DIR_LH_PIN, forward ? HIGH : LOW);
    
    // Release STOP and BRAKE for movement
    digitalWrite(STOP_LH_PIN, LOW);
    digitalWrite(BRAKE_LH_PIN, LOW);
    
    // Set PWM
    analogWrite(PWM_LH_PIN, pwm_value);
    current_pwm_left = speed;
    Serial.print("DEBUG: Left motor PWM=");
    Serial.print(pwm_value);
    Serial.print(" to pin ");
    Serial.println(PWM_LH_PIN);
  }
  else if (motor == RIGHT) {
    // Set direction for right motor
    digitalWrite(DIR_RH_PIN, forward ? HIGH : LOW);
    
    // Release STOP and BRAKE for movement
    digitalWrite(STOP_RH_PIN, LOW);
    digitalWrite(BRAKE_RH_PIN, LOW);
    
    // Set PWM
    analogWrite(PWM_RH_PIN, pwm_value);
    current_pwm_right = speed;
    Serial.print("DEBUG: Right motor PWM=");
    Serial.print(pwm_value);
    Serial.print(" to pin ");
    Serial.println(PWM_RH_PIN);
  }
}

void sendTelemetry() {
  // Josh Newans style telemetry
  Serial.print("DATA,");
  Serial.print(current_pwm_left);
  Serial.print(",");
  Serial.print(current_pwm_right);
  Serial.print(",");
  Serial.print(millis());
  Serial.print(",");
  Serial.println(motors_enabled ? "ENABLED" : "DISABLED");
}

// Emergency stop function
void emergencyStop() {
  // Activate STOP and BRAKE for both motors
  digitalWrite(STOP_LH_PIN, HIGH);
  digitalWrite(BRAKE_LH_PIN, HIGH);
  digitalWrite(STOP_RH_PIN, HIGH);
  digitalWrite(BRAKE_RH_PIN, HIGH);
  
  // Set PWM to zero
  analogWrite(PWM_LH_PIN, 0);
  analogWrite(PWM_RH_PIN, 0);
  
  current_pwm_left = 0;
  current_pwm_right = 0;
  motors_enabled = false;
  Serial.println("EMERGENCY_STOP");
}

// Test function for motor validation
void motorTest() {
  Serial.println("MOTOR_TEST_START");
  
  // Test left motor
  Serial.println("Testing left motor...");
  setMotorSpeed(LEFT, 100);
  delay(1000);
  setMotorSpeed(LEFT, 0);
  delay(500);
  
  // Test right motor  
  Serial.println("Testing right motor...");
  setMotorSpeed(RIGHT, 100);
  delay(1000);
  setMotorSpeed(RIGHT, 0);
  delay(500);
  
  // Test both motors
  Serial.println("Testing both motors...");
  setMotorSpeeds(100, 100);
  delay(1000);
  setMotorSpeeds(0, 0);
  
  Serial.println("MOTOR_TEST_COMPLETE");
}

// EEPROM functions for persistent PPR storage
void initializeEEPROM() {
  // Check if EEPROM has been initialized
  if (EEPROM.read(EEPROM_MAGIC_ADDRESS) != EEPROM_MAGIC_VALUE) {
    // First time initialization
    EEPROM.write(EEPROM_MAGIC_ADDRESS, EEPROM_MAGIC_VALUE);
    savePPRToEEPROM(PULSES_PER_REV);  // Save default PPR
    Serial.println("EEPROM_INITIALIZED: Default PPR saved");
  } else {
    Serial.println("EEPROM_READY: Previous configuration found");
  }
}

void savePPRToEEPROM(int ppr) {
  // Save PPR as 2 bytes (int) to EEPROM
  EEPROM.write(EEPROM_PPR_ADDRESS, ppr & 0xFF);         // Low byte
  EEPROM.write(EEPROM_PPR_ADDRESS + 1, (ppr >> 8) & 0xFF); // High byte
  Serial.print("EEPROM_SAVED: PPR ");
  Serial.print(ppr);
  Serial.println(" saved to EEPROM");
}

int loadPPRFromEEPROM() {
  // Load PPR from EEPROM (2 bytes)
  int ppr = EEPROM.read(EEPROM_PPR_ADDRESS) | (EEPROM.read(EEPROM_PPR_ADDRESS + 1) << 8);
  
  // Validation: if out of range, use default
  if (ppr < 1 || ppr > 10000) {
    ppr = PULSES_PER_REV;
    Serial.print("EEPROM_INVALID: Using default PPR ");
    Serial.println(ppr);
  } else {
    Serial.print("EEPROM_LOADED: PPR ");
    Serial.print(ppr);
    Serial.println(" loaded from EEPROM");
  }
  
  return ppr;
}

// Calibration functions
void startCalibration() {
  motor_pulse_count = 0;
  opto_revolution_count = 0;
  calibration_active = true;
  calibration_start_time = millis();
  
  // Read initial states
  last_opto_state = digitalRead(OPTO_ENCODER_PIN);
  last_motor_pulse_state = digitalRead(MOTOR_PULSE_PIN);
  
  Serial.println("CALIBRATION_STARTED: Connect opto encoder to pin 4, using RIGHT motor Hall sensor (pin 3)");
  Serial.println("CALIBRATION_INFO: Run motor at constant speed and observe full revolutions");
}

void stopCalibration() {
  calibration_active = false;
  unsigned long calibration_time = millis() - calibration_start_time;
  
  Serial.println("CALIBRATION_STOPPED");
  Serial.print("CALIBRATION_SUMMARY: ");
  Serial.print(motor_pulse_count);
  Serial.print(" motor pulses, ");
  Serial.print(opto_revolution_count);
  Serial.print(" revolutions in ");
  Serial.print(calibration_time);
  Serial.println(" ms");
  
  if (opto_revolution_count > 0) {
    float calculated_ppr = calculatePPR();
    Serial.print("CALCULATED_PPR: ");
    Serial.print(calculated_ppr, 2);
    Serial.println(" pulses/revolution");
  }
}

void checkCalibrationPins() {
  // Check opto encoder (revolution detection)
  bool current_opto_state = digitalRead(OPTO_ENCODER_PIN);
  if (current_opto_state != last_opto_state && current_opto_state == LOW) {
    // Falling edge detected = one revolution completed
    opto_revolution_count++;
    Serial.print("REVOLUTION_DETECTED: ");
    Serial.println(opto_revolution_count);
  }
  last_opto_state = current_opto_state;
  
  // Check motor pulse input
  bool current_motor_pulse_state = digitalRead(MOTOR_PULSE_PIN);
  if (current_motor_pulse_state != last_motor_pulse_state && current_motor_pulse_state == LOW) {
    // Falling edge detected = one motor pulse
    motor_pulse_count++;
    
    // Report every 100 pulses to avoid spam
    if (motor_pulse_count % 100 == 0) {
      Serial.print("MOTOR_PULSE_COUNT: ");
      Serial.println(motor_pulse_count);
    }
  }
  last_motor_pulse_state = current_motor_pulse_state;
}

float calculatePPR() {
  if (opto_revolution_count == 0) return 0.0;
  return (float)motor_pulse_count / (float)opto_revolution_count;
}

void diagnosticPins() {
  Serial.println("=== PIN DIAGNOSTIC ===");
  
  // Read current states
  bool opto_state = digitalRead(OPTO_ENCODER_PIN);
  bool motor_pulse_state = digitalRead(MOTOR_PULSE_PIN);
  bool left_hall_state = digitalRead(HALL_LH_PIN);
  bool right_hall_state = digitalRead(HALL_RH_PIN);
  
  Serial.print("OPTO_ENCODER (Pin 4): ");
  Serial.println(opto_state ? "HIGH" : "LOW");
  
  Serial.print("MOTOR_PULSE (Pin 3/RIGHT_HALL): ");
  Serial.println(motor_pulse_state ? "HIGH" : "LOW");
  
  Serial.print("LEFT_HALL (Pin 2): ");
  Serial.println(left_hall_state ? "HIGH" : "LOW");
  
  Serial.print("RIGHT_HALL (Pin 3): ");
  Serial.println(right_hall_state ? "HIGH" : "LOW");
  
  Serial.print("Current PWM -> Left: ");
  Serial.print(current_pwm_left);
  Serial.print(", Right: ");
  Serial.println(current_pwm_right);
  
  if (calibration_active) {
    Serial.print("CALIBRATION ACTIVE - Motor pulses: ");
    Serial.print(motor_pulse_count);
    Serial.print(", Opto revolutions: ");
    Serial.println(opto_revolution_count);
  } else {
    Serial.println("CALIBRATION INACTIVE");
  }
  
  Serial.println("======================");
}