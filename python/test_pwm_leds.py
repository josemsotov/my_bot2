#!/usr/bin/env python3
"""
Test PWM con LEDs - Verificación directa de señales PWM
Este test ayuda a confirmar que el Arduino genera PWM correcto
"""
import serial
import time

def test_pwm_with_leds():
    """
    Test PWM directo - conectar LEDs en pines 9 y 6 para ver PWM visual
    """
    print("🔧 PWM LED TEST - Conecta LEDs en pines 9 y 6")
    print("=" * 60)
    print("📋 INSTRUCCIONES:")
    print("   1. Conecta LED + resistor 220Ω entre pin 9 y GND")
    print("   2. Conecta LED + resistor 220Ω entre pin 6 y GND") 
    print("   3. Los LEDs deben cambiar de brillo con PWM")
    print("=" * 60)
    
    try:
        print("🔌 Conectando a COM12...")
        ser = serial.Serial('COM12', 57600, timeout=2)
        time.sleep(3)
        
        # Test sequence
        test_commands = [
            ("o 50 0", "Motor izq PWM=50 (LED pin 9 debe brillar medio)"),
            ("o 100 0", "Motor izq PWM=100 (LED pin 9 debe brillar más)"),
            ("o 255 0", "Motor izq PWM=255 (LED pin 9 brillo máximo)"),
            ("o 0 50", "Motor der PWM=50 (LED pin 6 debe brillar medio)"),
            ("o 0 100", "Motor der PWM=100 (LED pin 6 debe brillar más)"),
            ("o 0 255", "Motor der PWM=255 (LED pin 6 brillo máximo)"),
            ("o 100 100", "Ambos PWM=100 (ambos LEDs brillando)"),
            ("o 255 255", "Ambos PWM=255 (ambos LEDs máximo brillo)"),
            ("s", "STOP - ambos LEDs deben apagarse")
        ]
        
        for i, (cmd, description) in enumerate(test_commands):
            print(f"\n🔹 Test {i+1}/9: {description}")
            print(f"📤 Enviando: '{cmd}'")
            
            ser.flushInput()
            ser.write((cmd + '\n').encode())
            time.sleep(1)
            
            # Leer respuesta
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            
            # Buscar confirmaciones PWM
            for line in response.split('\n'):
                if 'PWM' in line and ('DEBUG' in line or 'PWM_SET' in line):
                    print(f"✅ Confirmado: {line.strip()}")
            
            input("   👁️ Presiona ENTER después de verificar los LEDs...")
        
        ser.close()
        print("\n✅ Test PWM con LEDs completado")
        
    except Exception as e:
        print(f"❌ Error: {e}")

def test_basic_arduino_pwm():
    """
    Test básico de Arduino PWM sin driver
    """
    print("\n🔧 Test básico Arduino PWM")
    print("=" * 40)
    
    try:
        ser = serial.Serial('COM12', 57600, timeout=2)
        time.sleep(2)
        
        print("📤 Enviando comando de diagnóstico...")
        ser.write(b'D\n')
        time.sleep(2)
        
        response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
        print("📋 Respuesta diagnóstico:")
        for line in response.split('\n'):
            if line.strip():
                print(f"   {line.strip()}")
        
        print("\n📤 Test PWM directo...")
        ser.write(b'o 128 128\n')
        time.sleep(1)
        
        response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
        print("📋 Respuesta PWM:")
        for line in response.split('\n'):
            if 'PWM' in line or 'DEBUG' in line:
                print(f"   {line.strip()}")
        
        ser.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🚀 INICIANDO TESTS PWM DIRECTO")
    print("=" * 60)
    
    choice = input("\n¿Qué test quieres hacer?\n1. PWM con LEDs (recomendado)\n2. Test básico\n3. Ambos\nOpción (1-3): ")
    
    if choice in ['1', '3']:
        test_pwm_with_leds()
    
    if choice in ['2', '3']:
        test_basic_arduino_pwm()
    
    print("\n🎯 IMPORTANTE:")
    print("   Si los LEDs NO cambian de brillo = problema en Arduino")
    print("   Si los LEDs SÍ cambian = problema en driver/conexiones")