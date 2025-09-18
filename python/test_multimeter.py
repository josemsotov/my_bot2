#!/usr/bin/env python3
"""
Guía de medición con multímetro - Verificación PWM en pines 9 y 6
"""
import serial
import time

def multimeter_test_guide():
    """
    Guía paso a paso para medir PWM con multímetro
    """
    print("🔧 GUÍA DE MEDICIÓN CON MULTÍMETRO")
    print("=" * 60)
    print("📋 PREPARACIÓN:")
    print("   1. Configurar multímetro en DC VOLTAGE (0-20V)")
    print("   2. Cable NEGRO del multímetro → GND del Arduino")
    print("   3. Cable ROJO del multímetro → Pin que vas a medir")
    print("=" * 60)
    
    try:
        print("\n🔌 Conectando a Arduino...")
        ser = serial.Serial('COM12', 57600, timeout=3)
        time.sleep(3)
        ser.flushInput()
        
        print("\n🎯 MEDICIONES PASO A PASO:")
        print("=" * 60)
        
        # Test sequence with specific voltages
        test_steps = [
            (0, "0.00V", "PWM=0 → Voltaje debe ser 0V"),
            (51, "1.00V", "PWM=51 → Voltaje debe ser ~1.0V"),
            (102, "2.00V", "PWM=102 → Voltaje debe ser ~2.0V"), 
            (153, "3.00V", "PWM=153 → Voltaje debe ser ~3.0V"),
            (204, "4.00V", "PWM=204 → Voltaje debe ser ~4.0V"),
            (255, "5.00V", "PWM=255 → Voltaje debe ser 5.0V")
        ]
        
        print("\n🔹 MEDICIÓN PIN 9 (Motor Izquierdo):")
        print("   📍 Cable ROJO del multímetro en PIN 9")
        input("   ⏸️ Presiona ENTER cuando esté listo...")
        
        for pwm, expected_v, description in test_steps:
            print(f"\n   📤 Enviando PWM={pwm}")
            ser.write(f'o {pwm} 0\n'.encode())
            time.sleep(1)
            
            # Confirmar comando
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            for line in response.split('\n'):
                if 'PWM_SET' in line:
                    print(f"   ✅ Confirmado: {line.strip()}")
                    break
            
            measured = input(f"   📐 {description}\n   ❓ ¿Qué voltaje mides? (Enter para continuar): ")
            if measured.strip():
                try:
                    voltage = float(measured)
                    expected = (pwm / 255.0) * 5.0
                    if abs(voltage - expected) < 0.3:
                        print(f"   ✅ CORRECTO: {voltage}V (esperado: {expected:.2f}V)")
                    else:
                        print(f"   ⚠️ DIFERENCIA: {voltage}V (esperado: {expected:.2f}V)")
                except:
                    pass
        
        print("\n🔹 MEDICIÓN PIN 6 (Motor Derecho):")
        print("   📍 Mover cable ROJO del multímetro a PIN 6")
        input("   ⏸️ Presiona ENTER cuando esté listo...")
        
        for pwm, expected_v, description in test_steps:
            print(f"\n   📤 Enviando PWM={pwm}")
            ser.write(f'o 0 {pwm}\n'.encode())
            time.sleep(1)
            
            # Confirmar comando
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            for line in response.split('\n'):
                if 'PWM_SET' in line:
                    print(f"   ✅ Confirmado: {line.strip()}")
                    break
            
            measured = input(f"   📐 {description}\n   ❓ ¿Qué voltaje mides? (Enter para continuar): ")
            if measured.strip():
                try:
                    voltage = float(measured)
                    expected = (pwm / 255.0) * 5.0
                    if abs(voltage - expected) < 0.3:
                        print(f"   ✅ CORRECTO: {voltage}V (esperado: {expected:.2f}V)")
                    else:
                        print(f"   ⚠️ DIFERENCIA: {voltage}V (esperado: {expected:.2f}V)")
                except:
                    pass
        
        # Reset motors
        print("\n🔹 Reseteando motores...")
        ser.write(b's\n')
        time.sleep(1)
        ser.close()
        
        print("\n" + "=" * 60)
        print("🎯 INTERPRETACIÓN DE RESULTADOS:")
        print("=" * 60)
        print("✅ Si voltajes son CORRECTOS (0V → 1V → 2V → 3V → 4V → 5V):")
        print("   → Arduino PWM funciona perfectamente")
        print("   → Problema está en el driver ZS-X11H o conexiones")
        print("   → Verificar alimentación 12V del driver")
        print("   → Verificar cables PWM hacia el driver")
        print("\n❌ Si voltajes NO cambian o están incorrectos:")
        print("   → Problema en el Arduino o configuración")
        print("   → Revisar conexiones del Arduino")
        print("   → Posible falla en pines PWM del Arduino")
        
    except Exception as e:
        print(f"❌ Error: {e}")

def driver_connection_check():
    """
    Verificación específica de conexiones del driver
    """
    print("\n🔧 VERIFICACIÓN CONEXIONES DRIVER ZS-X11H")
    print("=" * 60)
    print("📋 CHECKLIST CONEXIONES:")
    print("   ☐ Driver tiene alimentación 12V (LED indicador encendido)")
    print("   ☐ GND común entre Arduino y driver")
    print("   ☐ Cable blanco (PWM) del driver conectado a pin 9 Arduino")
    print("   ☐ Cable blanco (PWM) del driver conectado a pin 6 Arduino")
    print("   ☐ Cables de dirección conectados (DIR pins 7 y 10)")
    print("   ☐ Cables STOP conectados (pins 8 y 11)")
    print("   ☐ Cables BRAKE conectados (pins 12 y 13)")
    print("   ☐ Motores conectados al driver")
    print("\n💡 PUNTO CRÍTICO:")
    print("   Si multímetro muestra voltajes correctos pero motores no giran:")
    print("   → El problema NO está en el Arduino")
    print("   → El problema está en driver/alimentación/conexiones motor")

if __name__ == "__main__":
    print("🚀 VERIFICACIÓN CON MULTÍMETRO")
    
    choice = input("\n¿Qué quieres hacer?\n1. Guía medición PWM con multímetro\n2. Checklist conexiones driver\n3. Ambos\nOpción (1-3): ")
    
    if choice in ['1', '3']:
        multimeter_test_guide()
    
    if choice in ['2', '3']:
        driver_connection_check()
        
    print("\n🎯 SIGUIENTE PASO:")
    print("   Después de las mediciones, sabremos exactamente dónde está el problema")