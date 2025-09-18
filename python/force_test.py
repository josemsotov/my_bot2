#!/usr/bin/env python3
"""
🔧 LIBERADOR DE PUERTOS Y TEST DIRECTO
======================================
Script para liberar puertos ocupados y probar conexión directa
"""

import serial
import serial.tools.list_ports
import time
import sys

def force_close_port(port_name):
    """Intentar cerrar conexiones abiertas a un puerto"""
    print(f"🔧 Intentando liberar {port_name}...")
    try:
        # Intentar abrir y cerrar inmediatamente para "limpiar" el puerto
        temp_serial = serial.Serial(port_name, 9600, timeout=0.5)
        temp_serial.close()
        time.sleep(0.5)
        print(f"✅ {port_name} liberado")
        return True
    except:
        print(f"⚠️ {port_name} aún ocupado")
        return False

def quick_test_arduino(port_name, baud_rate=38400):
    """Test rápido del Arduino"""
    print(f"\n🚀 TEST RÁPIDO: {port_name} @ {baud_rate}")
    print("-" * 40)
    
    try:
        # Abrir puerto con timeout corto
        ser = serial.Serial(port_name, baud_rate, timeout=1, write_timeout=1)
        print(f"✅ {port_name} abierto")
        
        # Limpiar buffers
        ser.flushInput()
        ser.flushOutput()
        time.sleep(0.3)
        
        # Verificar datos espontáneos
        if ser.in_waiting > 0:
            data = ser.read_all().decode('utf-8', errors='ignore')
            print(f"📥 Datos espontáneos: '{data.strip()}'")
        
        # Enviar comando simple
        print("📤 Enviando 'PING'...")
        ser.write(b"PING\n")
        ser.flush()
        
        # Esperar respuesta corta
        time.sleep(0.5)
        if ser.in_waiting > 0:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Respuesta: '{response}'")
            
            if response:
                print(f"🎉 {port_name} RESPONDE CORRECTAMENTE!")
                ser.close()
                return True
        
        print(f"⚠️ {port_name} abierto pero sin respuesta")
        ser.close()
        return False
        
    except serial.SerialException as e:
        if "write timeout" in str(e).lower():
            print(f"⏰ Write timeout en {port_name}")
        elif "access is denied" in str(e).lower():
            print(f"❌ {port_name} aún ocupado")
        else:
            print(f"❌ Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False

def main():
    print("🔧 LIBERADOR DE PUERTOS Y TEST DIRECTO")
    print("=" * 50)
    
    # Intentar liberar COM12 primero
    print("🎯 LIBERANDO COM12...")
    force_close_port("COM12")
    time.sleep(1)
    
    # Test COM12 (Arduino USB)
    success_usb = quick_test_arduino("COM12", 38400)
    
    if success_usb:
        print("\n🏆 ARDUINO USB FUNCIONA - Usar COM12 para control")
    else:
        print("\n📱 Arduino USB no disponible, probando Bluetooth...")
        
        # Probar diferentes baudrates en COM6
        baudrates = [38400, 9600, 115200]
        for baud in baudrates:
            print(f"\n🔧 Probando COM6 @ {baud} baudios...")
            if quick_test_arduino("COM6", baud):
                print(f"🎉 COM6 funciona a {baud} baudios!")
                break
        else:
            print("\n❌ Ningún puerto Bluetooth responde")
    
    print("\n" + "="*50)

if __name__ == "__main__":
    main()