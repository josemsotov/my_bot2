#!/usr/bin/env python3
"""
🔓 LIBERADOR FORZADO DE PUERTO COM12
===================================
Script para forzar la liberación de COM12 y verificar acceso
"""

import serial
import serial.tools.list_ports
import time
import sys
import threading

def aggressive_port_release(port_name):
    """Liberación agresiva del puerto"""
    print(f"🔧 LIBERACIÓN AGRESIVA DE {port_name}")
    print("-" * 40)
    
    # Método 1: Múltiples intentos de apertura/cierre
    for attempt in range(5):
        try:
            print(f"🔄 Intento {attempt + 1}/5...")
            ser = serial.Serial(port_name, 9600, timeout=0.1)
            time.sleep(0.1)
            ser.close()
            print(f"✅ Intento {attempt + 1} exitoso")
            time.sleep(0.2)
        except Exception as e:
            print(f"❌ Intento {attempt + 1}: {e}")
            time.sleep(0.5)
    
    # Método 2: Intentar con diferentes configuraciones
    baudrates = [9600, 38400, 115200]
    for baud in baudrates:
        try:
            print(f"🔧 Probando liberación a {baud} baudios...")
            ser = serial.Serial(port_name, baud, timeout=0.1, write_timeout=0.1)
            ser.close()
            print(f"✅ Liberado a {baud}")
            time.sleep(0.1)
        except Exception as e:
            print(f"⚠️ {baud}: {e}")
    
    print("🔄 Esperando estabilización...")
    time.sleep(2)

def test_port_access(port_name, baud_rate=38400):
    """Test de acceso al puerto"""
    print(f"\n🧪 TEST DE ACCESO: {port_name} @ {baud_rate}")
    print("-" * 40)
    
    try:
        print("🔓 Intentando abrir puerto...")
        ser = serial.Serial(port_name, baud_rate, timeout=2, write_timeout=2)
        print("✅ Puerto abierto exitosamente!")
        
        # Limpiar buffers
        ser.flushInput()
        ser.flushOutput()
        time.sleep(0.5)
        
        # Test de escritura
        print("📤 Probando envío de datos...")
        ser.write(b"PING\n")
        ser.flush()
        print("✅ Envío exitoso!")
        
        # Test de lectura
        print("📥 Esperando respuesta...")
        time.sleep(1)
        
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Respuesta recibida: '{response}'")
            
            if response:
                print("🎉 COMUNICACIÓN BIDIRECCIONAL EXITOSA!")
                ser.close()
                return True
        else:
            print("⏳ Sin respuesta del dispositivo")
        
        # Enviar comando adicional
        print("🎮 Probando comando adicional...")
        ser.write(b"STATUS\n")
        ser.flush()
        time.sleep(0.5)
        
        if ser.in_waiting > 0:
            status_response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📊 Estado: '{status_response}'")
        
        ser.close()
        print("✅ Puerto liberado correctamente")
        return True
        
    except serial.SerialException as e:
        error_msg = str(e).lower()
        if "access is denied" in error_msg:
            print("❌ ACCESO DENEGADO - Puerto aún ocupado")
            return False
        elif "could not open port" in error_msg:
            print("❌ NO SE PUEDE ABRIR - Puerto no disponible")
            return False
        elif "write timeout" in error_msg:
            print("⏰ WRITE TIMEOUT - Dispositivo no responde")
            return False
        else:
            print(f"❌ Error serial: {e}")
            return False
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False

def check_device_manager_status():
    """Verificar estado en Device Manager"""
    print("\n🔍 VERIFICANDO ESTADO DEL DISPOSITIVO")
    print("-" * 40)
    
    ports = serial.tools.list_ports.comports()
    com12_found = False
    
    for port in ports:
        if port.device == "COM12":
            com12_found = True
            print(f"✅ COM12 encontrado:")
            print(f"   📝 Descripción: {port.description}")
            print(f"   🔧 Hardware ID: {port.hwid}")
            print(f"   📍 Ubicación: {port.location}")
            
            # Verificar si es Arduino
            if "2341" in port.hwid:  # VID de Arduino
                print("   🎯 ARDUINO DETECTADO!")
            break
    
    if not com12_found:
        print("❌ COM12 no encontrado en sistema")
        return False
    
    return True

def main():
    """Función principal"""
    print("🔓 LIBERADOR FORZADO DE PUERTO COM12")
    print("=" * 50)
    
    # Verificar que COM12 existe
    if not check_device_manager_status():
        print("❌ COM12 no disponible en sistema")
        return
    
    # Intentar liberación agresiva
    aggressive_port_release("COM12")
    
    # Test inmediato de acceso
    success = test_port_access("COM12", 38400)
    
    if success:
        print("\n🏆 ¡COM12 LIBERADO Y FUNCIONAL!")
        print("✅ Puede proceder a usar el puerto para comunicación")
    else:
        print("\n❌ COM12 aún no accesible")
        print("💡 SUGERENCIAS:")
        print("   1. Desconectar físicamente el cable USB del Arduino")
        print("   2. Esperar 5 segundos")
        print("   3. Reconectar el cable USB")
        print("   4. Ejecutar este script nuevamente")
    
    print("\n" + "="*50)

if __name__ == "__main__":
    main()