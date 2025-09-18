#!/usr/bin/env python3
"""
Diagnóstico completo ZS-X11H - Verificar todas las señales del driver
"""
import serial
import time

def test_driver_pins():
    """
    Test completo de pines del driver ZS-X11H
    """
    print("🔧 DIAGNÓSTICO COMPLETO ZS-X11H DRIVER")
    print("=" * 60)
    print("📋 CONFIGURACIÓN DE PINES:")
    print("   PWM:  Pin 9 (izq), Pin 6 (der)")
    print("   DIR:  Pin 7 (izq), Pin 10 (der)")  
    print("   STOP: Pin 8 (izq), Pin 11 (der)")
    print("   BRAKE:Pin 12 (izq), Pin 13 (der)")
    print("=" * 60)
    
    try:
        print("🔌 Conectando a COM12...")
        ser = serial.Serial('COM12', 57600, timeout=3)
        time.sleep(3)
        
        # Limpiar buffer
        ser.flushInput()
        
        print("\n🔹 1. Verificando estado inicial del driver...")
        ser.write(b'D\n')
        time.sleep(2)
        response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
        print("📋 Estado inicial:")
        for line in response.split('\n'):
            if line.strip():
                print(f"   {line.strip()}")
        
        print("\n🔹 2. Test PWM progresivo...")
        pwm_values = [25, 50, 100, 150, 200, 255]
        
        for pwm in pwm_values:
            print(f"\n   📤 PWM = {pwm}")
            ser.flushInput()
            ser.write(f'o {pwm} 0\n'.encode())
            time.sleep(1)
            
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            for line in response.split('\n'):
                if 'PWM' in line and ('DEBUG' in line or 'PWM_SET' in line):
                    print(f"   ✅ {line.strip()}")
            
            # Medir voltaje teórico
            voltage = (pwm / 255.0) * 5.0
            print(f"   📊 Voltaje teórico pin 9: {voltage:.2f}V")
            
            time.sleep(1)
        
        print("\n🔹 3. Test ambos motores...")
        ser.write(b'o 100 100\n')
        time.sleep(2)
        response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
        print("📋 Ambos motores:")
        for line in response.split('\n'):
            if 'PWM' in line:
                print(f"   {line.strip()}")
        
        print("\n🔹 4. Test STOP...")
        ser.write(b's\n')
        time.sleep(1)
        response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
        print("📋 Comando STOP:")
        for line in response.split('\n'):
            if line.strip():
                print(f"   {line.strip()}")
        
        ser.close()
        
        print("\n" + "=" * 60)
        print("🎯 VERIFICACIONES MANUALES REQUERIDAS:")
        print("=" * 60)
        print("1. 📐 Multímetro en pin 9: ¿Cambia voltaje 0-5V?")
        print("2. 📐 Multímetro en pin 6: ¿Cambia voltaje 0-5V?")
        print("3. 🔌 ¿Driver ZS-X11H tiene alimentación 12V?")
        print("4. 🔌 ¿GND común entre Arduino y driver?")
        print("5. 🔌 ¿Cables PWM bien conectados a driver?")
        print("6. 🔌 ¿Pines DIR/STOP/BRAKE conectados correctamente?")
        print("7. ⚡ ¿Driver tiene LED indicador encendido?")
        
    except Exception as e:
        print(f"❌ Error: {e}")

def create_pin_test_sketch():
    """
    Crear código de test directo para Arduino IDE
    """
    sketch_code = '''
/*
 * Test directo PWM - Arduino IDE
 * Cargar este código para test independiente
 */

void setup() {
  Serial.begin(57600);
  
  // Configurar pines PWM
  pinMode(9, OUTPUT);   // Left PWM
  pinMode(6, OUTPUT);   // Right PWM
  
  Serial.println("PWM Test Ready - pins 9 and 6");
}

void loop() {
  // Ciclo PWM automático
  for (int pwm = 0; pwm <= 255; pwm += 25) {
    analogWrite(9, pwm);
    analogWrite(6, pwm);
    
    Serial.print("PWM: ");
    Serial.print(pwm);
    Serial.print(" - Voltage: ");
    Serial.print((pwm / 255.0) * 5.0);
    Serial.println("V");
    
    delay(2000);  // 2 segundos en cada nivel
  }
  
  // Apagar
  analogWrite(9, 0);
  analogWrite(6, 0);
  Serial.println("PWM OFF - cycle complete");
  delay(3000);
}
'''
    
    print("\n📝 CÓDIGO DE TEST INDEPENDIENTE:")
    print("=" * 60)
    print("Para test con Arduino IDE, usa este código:")
    print("=" * 60)
    print(sketch_code)
    print("=" * 60)

if __name__ == "__main__":
    print("🚀 DIAGNÓSTICO ZS-X11H DRIVER")
    
    choice = input("\n¿Qué quieres hacer?\n1. Test driver completo\n2. Ver código test Arduino IDE\n3. Ambos\nOpción (1-3): ")
    
    if choice in ['1', '3']:
        test_driver_pins()
    
    if choice in ['2', '3']:
        create_pin_test_sketch()
    
    print("\n💡 PRÓXIMOS PASOS:")
    print("   1. Si multímetro NO muestra cambios = problema Arduino")
    print("   2. Si multímetro SÍ muestra cambios = problema driver/conexiones") 
    print("   3. Verificar alimentación 12V del driver")
    print("   4. Verificar conexiones GND comunes")