#!/usr/bin/env python3
"""
Test estado de pines de control ZS-X11H
Verificar que STOP y BRAKE no estén interfiriendo con PWM
"""
import serial
import time

def test_control_pins():
    """
    Test específico de pines de control del driver
    """
    print("🔧 TEST PINES DE CONTROL ZS-X11H")
    print("=" * 50)
    print("📋 VERIFICANDO:")
    print("   STOP_LH_PIN (8): debe estar LOW")
    print("   BRAKE_LH_PIN (12): debe estar LOW") 
    print("   STOP_RH_PIN (11): debe estar LOW")
    print("   BRAKE_RH_PIN (13): debe estar LOW")
    print("=" * 50)
    
    try:
        ser = serial.Serial('COM12', 57600, timeout=3)
        time.sleep(3)
        
        print("\n🔹 1. Verificando estado inicial...")
        ser.write(b'D\n')
        time.sleep(2)
        response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
        
        print("📋 Estado del sistema:")
        for line in response.split('\n'):
            if line.strip():
                print(f"   {line.strip()}")
        
        print("\n🔹 2. Test PWM con verificación de pines...")
        test_sequence = [
            ("o 0 0", "Motores en cero"),
            ("o 50 0", "Motor izquierdo PWM=50"),
            ("o 100 0", "Motor izquierdo PWM=100"),
            ("o 0 50", "Motor derecho PWM=50"),
            ("o 0 100", "Motor derecho PWM=100"),
            ("o 100 100", "Ambos motores PWM=100"),
            ("s", "STOP command")
        ]
        
        for cmd, desc in test_sequence:
            print(f"\n   📤 {desc}: '{cmd}'")
            ser.flushInput()
            ser.write((cmd + '\n').encode())
            time.sleep(1.5)
            
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            
            # Buscar mensajes específicos
            found_pwm = False
            found_stop = False
            
            for line in response.split('\n'):
                line = line.strip()
                if 'PWM' in line and 'DEBUG' in line:
                    print(f"   ✅ {line}")
                    found_pwm = True
                elif 'PWM_SET' in line:
                    print(f"   ✅ {line}")
                elif 'STOP' in line:
                    print(f"   ⚠️ {line}")
                    found_stop = True
            
            if not found_pwm and cmd.startswith('o') and ('50' in cmd or '100' in cmd):
                print("   ❌ NO se detectó confirmación PWM - posible problema")
                
            if found_stop and cmd != 's':
                print("   ❌ STOP activado cuando NO debería - problema crítico")
        
        ser.close()
        
        print("\n" + "=" * 50)
        print("🎯 DIAGNOSIS:")
        print("=" * 50)
        print("Si NO aparecen mensajes 'DEBUG: Left/Right motor PWM':")
        print("   → Los pines STOP/BRAKE pueden estar bloqueando PWM")
        print("   → Verificar cableado de pines 8, 11, 12, 13")
        print("   → Verificar que STOP/BRAKE estén en LOW")
        print("\nSi aparecen mensajes PWM pero motores no giran:")
        print("   → PWM llega correctamente al driver")  
        print("   → Problema en alimentación del driver")
        print("   → Problema en conexiones motor-driver")
        
    except Exception as e:
        print(f"❌ Error: {e}")

def create_simple_pwm_test():
    """
    Código de test simple para verificar PWM sin driver
    """
    print("\n📝 CÓDIGO TEST SIMPLE PWM (sin driver):")
    print("=" * 60)
    
    code = '''
// Test PWM directo en pins 9 y 6
void setup() {
  Serial.begin(57600);
  pinMode(9, OUTPUT);   // Pin PWM izquierdo
  pinMode(6, OUTPUT);   // Pin PWM derecho
  Serial.println("Test PWM simple iniciado");
}

void loop() {
  // Test escalonado
  int pwm_values[] = {0, 50, 100, 150, 200, 255};
  
  for (int i = 0; i < 6; i++) {
    int pwm = pwm_values[i];
    
    analogWrite(9, pwm);  // Pin izquierdo
    analogWrite(6, pwm);  // Pin derecho
    
    Serial.print("PWM = ");
    Serial.print(pwm);
    Serial.print(" -> Voltaje teórico = ");
    Serial.print((pwm / 255.0) * 5.0, 2);
    Serial.println("V");
    
    delay(3000);  // 3 segundos en cada nivel
  }
  
  Serial.println("Ciclo completado, repitiendo...");
  delay(2000);
}
'''
    
    print(code)
    print("=" * 60)
    print("📋 INSTRUCCIONES:")
    print("1. Cargar este código en Arduino IDE")
    print("2. Medir voltaje en pin 9 y pin 6 con multímetro")
    print("3. Voltajes deben cambiar: 0V → 0.98V → 1.96V → 2.94V → 3.92V → 5V")

if __name__ == "__main__":
    print("🚀 DIAGNÓSTICO PINES DE CONTROL")
    
    choice = input("\n¿Qué quieres hacer?\n1. Test pines de control\n2. Ver código test simple\n3. Ambos\nOpción (1-3): ")
    
    if choice in ['1', '3']:
        test_control_pins()
    
    if choice in ['2', '3']:
        create_simple_pwm_test()