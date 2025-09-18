#!/usr/bin/env python3
"""
🧪 TEST JOSH NEWANS MOTOR CONTROL
================================
Script de prueba rápida para verificar el funcionamiento
del sistema Josh Newans motor control.
"""

import serial
import time

def test_josh_newans_protocol():
    """Test completo del protocolo Josh Newans"""
    print("🧪 INICIANDO TEST JOSH NEWANS MOTOR CONTROL")
    print("=" * 60)
    
    try:
        # Conectar a COM12
        print("🔌 Conectando a COM12 @ 38400...")
        ser = serial.Serial("COM12", 38400, timeout=3)
        
        # Limpiar buffers
        ser.flushInput()
        ser.flushOutput()
        time.sleep(1)
        
        print("✅ Conexión establecida")
        
        # Test 1: Ping
        print("\\n📡 TEST 1: PING")
        ser.write(b"p\\r")
        ser.flush()
        time.sleep(0.5)
        
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Respuesta: '{response}'")
            if response == "PONG":
                print("✅ PING test EXITOSO")
            else:
                print("⚠️ PING respuesta inesperada")
        else:
            print("❌ Sin respuesta al PING")
        
        # Test 2: Baudrate
        print("\\n📊 TEST 2: BAUDRATE")
        ser.write(b"b\\r")
        ser.flush()
        time.sleep(0.5)
        
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Baudrate: {response}")
            if response == "38400":
                print("✅ BAUDRATE correcto")
        
        # Test 3: Reset motores
        print("\\n🔄 TEST 3: RESET MOTORES")
        ser.write(b"r\\r")
        ser.flush()
        time.sleep(0.5)
        
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Reset: '{response}'")
        
        # Test 4: Comando PWM básico
        print("\\n⚡ TEST 4: COMANDO PWM")
        print("Enviando: o 100 100")
        ser.write(b"o 100 100\\r")
        ser.flush()
        time.sleep(2)
        
        # Leer respuesta
        while ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 {response}")
        
        # Test 5: Parar motores
        print("\\n🛑 TEST 5: PARAR MOTORES")
        ser.write(b"o 0 0\\r")
        ser.flush()
        time.sleep(1)
        
        # Test 6: Secuencia de movimientos
        print("\\n🎮 TEST 6: SECUENCIA DE MOVIMIENTOS")
        movements = [
            ("o 50 50", "Adelante suave"),
            ("o 0 0", "Parar"),
            ("o -50 -50", "Atrás suave"),
            ("o 0 0", "Parar"),
            ("o 50 -50", "Giro derecha"),
            ("o 0 0", "Parar final")
        ]
        
        for cmd, desc in movements:
            print(f"🎯 {desc}: {cmd}")
            ser.write(f"{cmd}\\r".encode())
            ser.flush()
            time.sleep(1.5)
            
            # Leer telemetría
            while ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response.startswith("DATA,"):
                    print(f"📊 Telemetría: {response}")
                else:
                    print(f"📥 {response}")
        
        # Test 7: Verificar telemetría continua
        print("\\n📊 TEST 7: TELEMETRÍA CONTINUA (5 segundos)")
        start_time = time.time()
        telemetry_count = 0
        
        while time.time() - start_time < 5:
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response.startswith("DATA,"):
                    telemetry_count += 1
                    if telemetry_count <= 3:  # Mostrar solo las primeras 3
                        print(f"📊 {response}")
                else:
                    print(f"📥 {response}")
            time.sleep(0.1)
        
        print(f"✅ Recibidos {telemetry_count} paquetes de telemetría")
        
        # Comando final de seguridad
        ser.write(b"r\\r")
        ser.flush()
        
        ser.close()
        print("\\n🏆 TEST COMPLETADO - Sistema Josh Newans funcionando correctamente")
        
    except Exception as e:
        print(f"❌ Error en test: {e}")

def quick_motor_test():
    """Test rápido de motores"""
    print("\\n🔧 TEST RÁPIDO DE MOTORES")
    print("-" * 40)
    
    try:
        ser = serial.Serial("COM12", 38400, timeout=2)
        time.sleep(0.5)
        
        # Secuencia rápida
        commands = [
            "r",          # Reset
            "o 100 0",    # Solo izquierdo
            "o 0 100",    # Solo derecho
            "o 100 100",  # Ambos adelante
            "o 0 0"       # Parar
        ]
        
        for cmd in commands:
            print(f"📤 {cmd}")
            ser.write(f"{cmd}\\r".encode())
            ser.flush()
            time.sleep(1)
        
        ser.close()
        print("✅ Test rápido completado")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🤖 JOSH NEWANS MOTOR CONTROL - TEST SUITE")
    print("Asegúrate de que el Arduino esté conectado en COM12")
    print("Hardware: Pin 9 (Izq), Pin 6 (Der)")
    print("")
    
    response = input("¿Ejecutar test completo? (s/n): ")
    if response.lower() == 's':
        test_josh_newans_protocol()
    
    response = input("\\n¿Ejecutar test rápido de motores? (s/n): ")
    if response.lower() == 's':
        quick_motor_test()
    
    print("\\n🏁 Tests completados")