/*********************************************************************
 *  CONFIGURACIÓN ESPECÍFICA PARA TU ROBOT
 *  Parámetros adaptados para compatibilidad con Josh Newans
 *********************************************************************/

#ifndef ROBOT_CONFIG_H
#define ROBOT_CONFIG_H

// ========================================
// PARÁMETROS FÍSICOS DEL ROBOT
// ========================================

// Dimensiones de ruedas
#define WHEEL_DIAMETER_M 0.20           // 20 cm
#define WHEEL_CIRCUMFERENCE_M 0.6283    // 20cm * π
#define WHEELBASE_M 0.70                // 70 cm entre ruedas

// Encoder configuration
#define PULSES_PER_REV 52               // 52 pulsos por revolución (CALIBRADO)
#define DISTANCE_PER_PULSE_M 0.012083   // metros por pulso (circumference/pulses)

// ========================================
// FACTORES DE CONVERSIÓN JOSH NEWANS
// ========================================

// Josh Newans assumptions
#define JOSH_WHEEL_DIAMETER_M 0.1524    // 6 inches
#define JOSH_WHEELBASE_M 0.2921         // 11.5 inches  
#define JOSH_PULSES_PER_REV 8384        // Pololu encoder
#define JOSH_CIRCUMFERENCE_M 0.4785     // Josh wheel circumference
#define JOSH_DISTANCE_PER_PULSE_M 0.0000571  // Josh distance per pulse

// Conversion factors
#define ENCODER_SCALE_FACTOR 161.23     // 8384/52 (Josh encoder / tu encoder)
#define WHEEL_SCALE_FACTOR 1.312        // 20/15.24
#define WHEELBASE_SCALE_FACTOR 2.396    // 70/29.21
#define ODOMETRY_SCALE_FACTOR 211.78    // Overall odometry scaling (161.23 * 1.312)

// ========================================
// CONFIGURACIÓN DE HARDWARE
// ========================================

// PWM pins (mantener configuración actual)
#define PWM_LH_PIN 9      // Left motor PWM
#define PWM_RH_PIN 6      // Right motor PWM

// Hall sensor pins
#define HALL_LH_PIN 2     // Left hall sensor (INT0)
#define HALL_RH_PIN 3     // Right hall sensor (INT1)

// ========================================
// CONFIGURACIÓN DRIVER ZS-X11H 
// ========================================

// Left motor control pins
#define DIR_LH_PIN 7      // Left motor direction (HIGH=forward)
#define STOP_LH_PIN 8     // Left motor stop (HIGH=stop)
#define BRAKE_LH_PIN 12   // Left motor brake (HIGH=brake)

// Right motor control pins  
#define DIR_RH_PIN 10     // Right motor direction (HIGH=forward)
#define STOP_RH_PIN 11    // Right motor stop (HIGH=stop)
#define BRAKE_RH_PIN 13   // Right motor brake (HIGH=brake)

// Calibration encoder pins
#define OPTO_ENCODER_PIN 4    // Opto encoder for revolution detection (digital pin)
#define MOTOR_PULSE_PIN 3     // Motor RIGHT Hall sensor (INT1) for pulse counting
// Note: Pin 3 is HALL_RH_PIN - using right motor Hall sensor for calibration
// Alternative pins: 7, 8, 10, 11, 12, 13 (avoid pin 13 if using onboard LED)

// Communication
#define BAUDRATE 57600    // Josh Newans compatible

// ========================================
// PARÁMETROS PID ADAPTADOS
// ========================================

// PID inicial conservador (ajustar experimentalmente)
#define INITIAL_KP 2      // Proporcional
#define INITIAL_KD 1      // Derivativo
#define INITIAL_KI 0      // Integral (empezar en 0)
#define INITIAL_KO 50     // Output scaling

// Límites PWM
#define MAX_PWM 255
#define MIN_PWM -255

// ========================================
// FUNCIONES DE CONVERSIÓN
// ========================================

// Convertir velocidad de Josh Newans a tu sistema
inline int convertJoshSpeedToYours(int josh_speed) {
    return (int)(josh_speed / ENCODER_SCALE_FACTOR);
}

// Convertir tu velocidad a equivalente Josh Newans
inline int convertYourSpeedToJosh(int your_speed) {
    return (int)(your_speed * ENCODER_SCALE_FACTOR);
}

// Convertir pulsos de encoder a distancia en metros
inline float convertPulsesToDistance(long pulses) {
    return pulses * DISTANCE_PER_PULSE_M;
}

// Convertir distancia en metros a pulsos de encoder
inline long convertDistanceToPulses(float distance_m) {
    return (long)(distance_m / DISTANCE_PER_PULSE_M);
}

// ========================================
// CONFIGURACIÓN DE SEGURIDAD
// ========================================

#define AUTO_STOP_INTERVAL 2000         // 2 segundos auto-stop
#define MAX_SPEED_CHANGE_PER_LOOP 10    // Límite de aceleración
#define TELEMETRY_INTERVAL 100          // 100ms telemetry rate

#endif // ROBOT_CONFIG_H