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

// Hardware pin definitions (matching current setup)
#define PWM_LH_PIN 9      // Left motor PWM
#define PWM_RH_PIN 6      // Right motor PWM
#define BAUDRATE 38400    // Match interface speed

// Command definitions (Josh Newans style)
#define MOTOR_RAW_PWM  'o'
#define GET_BAUDRATE   'b'
#define RESET_MOTORS   'r'
#define PING           'p'
#define MOTOR_STOP     's'

// Motor identifiers
#define LEFT  0
#define RIGHT 1

// Auto-stop safety feature
#define AUTO_STOP_INTERVAL 2000  // 2 seconds
unsigned long lastMotorCommand = 0;

// Command parsing variables
int arg = 0;
int index = 0;
char chr;
char cmd;
char argv1[16];
char argv2[16];
long arg1;
long arg2;

// Current motor speeds for tracking
int current_pwm_left = 0;
int current_pwm_right = 0;
bool motors_enabled = false;

void setup() {
  // Initialize serial communication
  Serial.begin(BAUDRATE);
  delay(500);
  
  // Initialize motor pins
  pinMode(PWM_LH_PIN, OUTPUT);
  pinMode(PWM_RH_PIN, OUTPUT);
  
  // Start with motors stopped
  setMotorSpeeds(0, 0);
  motors_enabled = true;
  
  Serial.println("JOSH_NEWANS_MOTOR_CONTROL_READY");
  Serial.print("BAUDRATE: ");
  Serial.println(BAUDRATE);
  Serial.println("Commands: o <PWM1> <PWM2>, r (reset), p (ping), s (stop)");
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
  
  // Auto-stop safety check
  if (motors_enabled && (millis() - lastMotorCommand) > AUTO_STOP_INTERVAL) {
    setMotorSpeeds(0, 0);
    Serial.println("AUTO_STOP_TRIGGERED");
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
      setMotorSpeeds(arg1, arg2);
      Serial.print("PWM_SET: L=");
      Serial.print(arg1);
      Serial.print(" R=");
      Serial.println(arg2);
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
  
  // Convert negative speeds to positive (simplified, no direction control)
  int pwm_value = abs(speed);
  
  if (motor == LEFT) {
    analogWrite(PWM_LH_PIN, pwm_value);
    current_pwm_left = speed;
  }
  else if (motor == RIGHT) {
    analogWrite(PWM_RH_PIN, pwm_value);
    current_pwm_right = speed;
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
  setMotorSpeeds(0, 0);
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