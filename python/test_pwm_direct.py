#!/usr/bin/env python3
"""
🧪 TEST PWM DIRECTO - Verificación de comandos ANALOG_SPEED
==========================================================
Test rápido para verificar que los comandos PWM lleguen al Arduino
"""

import serial
import time

def test_pwm_commands():
    """Test directo de comandos PWM"""
    print("🧪 TEST PWM DIRECTO")
    print("=" * 50)
    
    try:
        # Conectar a COM12
        print("🔗 Conectando a COM12 @ 38400...")
        ser = serial.Serial("COM12", 38400, timeout=2)
        print("✅ Conectado exitosamente")
        
        # Limpiar buffers
        ser.flushInput()
        ser.flushOutput()
        time.sleep(1)
        
        # Test 1: Verificar modo abierto
        print("\n📡 Verificando modo lazo abierto...")
        ser.write(b"OPEN_LOOP\n")
        ser.flush()
        time.sleep(0.5)
        
        # Test 2: PWM bajo (50)
        print("\n🔧 Test 1: PWM Bajo - LH=50, RH=50")
        ser.write(b"ANALOG_SPEED,50,50\n")
        ser.flush()
        time.sleep(2)
        
        # Leer respuesta
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Respuesta: {response}")
        
        # Test 3: PWM medio (128)
        print("\n🔧 Test 2: PWM Medio - LH=128, RH=128")
        ser.write(b"ANALOG_SPEED,128,128\n")
        ser.flush()
        time.sleep(2)
        
        # Test 4: PWM asimétrico
        print("\n🔧 Test 3: PWM Asimétrico - LH=100, RH=200")
        ser.write(b"ANALOG_SPEED,100,200\n")
        ser.flush()
        time.sleep(2)
        
        # Test 5: Parar
        print("\n🛑 Test 4: STOP")
        ser.write(b"STOP\n")
        ser.flush()
        time.sleep(1)
        
        # Leer todas las respuestas pendientes
        print("\n📥 Leyendo respuestas...")
        for i in range(5):
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    print(f"📡 {response}")
            time.sleep(0.5)
        
        print("\n✅ Test completado - ¿Se movieron los motores?")
        ser.close()
        
    except Exception as e:
        print(f"❌ Error en test: {e}")

def test_pwm_gradual():
    """Test gradual de PWM de 0 a 255"""
    print("\n🔄 TEST PWM GRADUAL")
    print("=" * 50)
    
    try:
        ser = serial.Serial("COM12", 38400, timeout=2)
        print("🔗 Conectado para test gradual")
        
        # Activar modo abierto
        ser.write(b"OPEN_LOOP\n")
        ser.flush()
        time.sleep(0.5)
        
        print("🎢 Subiendo PWM gradualmente de 0 a 100...")
        for pwm in range(0, 101, 10):
            command = f"ANALOG_SPEED,{pwm},{pwm}\n"
            print(f"📤 Enviando: PWM={pwm}")
            ser.write(command.encode())
            ser.flush()
            time.sleep(1)
        
        print("🛑 Parando motores...")
        ser.write(b"STOP\n")
        ser.flush()
        time.sleep(1)
        
        ser.close()
        print("✅ Test gradual completado")
        
    except Exception as e:
        print(f"❌ Error en test gradual: {e}")

if __name__ == "__main__":
    print("🚀 INICIANDO TEST PWM DIRECTO")
    print("IMPORTANTE: Verificar que los motores estén conectados")
    print("=" * 60)
    
    # Test básico
    test_pwm_commands()
    
    # Preguntar si hacer test gradual
    print("\n" + "="*60)
    response = input("¿Hacer test PWM gradual? (s/n): ")
    if response.lower() == 's':
        test_pwm_gradual()
    
    print("\n🏁 Tests completados")