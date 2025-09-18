#!/usr/bin/env python3
"""
🔧 TEST RAPIDO - Verificar Arduino USB vs Bluetooth
==================================================
"""

import serial
import serial.tools.list_ports
import time

def test_port(port, description=""):
    """Test rápido de comunicación con un puerto"""
    print(f"\n🧪 PROBANDO {port} {description}")
    print("-" * 50)
    
    try:
        # Abrir puerto con timeout corto
        print(f"📡 Abriendo {port} a 38400 baudios...")
        ser = serial.Serial(port, 38400, timeout=3, write_timeout=3)
        
        # Limpiar buffers
        ser.flushInput()
        ser.flushOutput()
        time.sleep(0.5)
        
        print(f"✅ {port} abierto exitosamente")
        
        # Test 1: Verificar si hay datos llegando automáticamente
        print(f"🔍 Verificando datos automáticos...")
        time.sleep(2)
        if ser.in_waiting > 0:
            data = ser.read_all().decode('utf-8', errors='ignore')
            print(f"📥 DATOS AUTOMÁTICOS: '{data.strip()}'")
        else:
            print("⏸️ Sin datos automáticos")
        
        # Test 2: Intentar enviar PING
        print(f"📤 Enviando PING...")
        try:
            ser.write(b"PING\n")
            ser.flush()
            print("✅ PING enviado correctamente")
            
            # Esperar respuesta
            time.sleep(2)
            if ser.in_waiting > 0:
                response = ser.read_all().decode('utf-8', errors='ignore')
                print(f"📥 RESPUESTA: '{response.strip()}'")
                return True
            else:
                print("⏸️ Sin respuesta al PING")
                return False
                
        except Exception as write_error:
            print(f"❌ ERROR ENVIANDO: {write_error}")
            return False
        
    except Exception as e:
        print(f"❌ ERROR ABRIENDO {port}: {e}")
        return False
    
    finally:
        try:
            if 'ser' in locals():
                ser.close()
                print(f"🔒 {port} cerrado")
        except:
            pass

def main():
    print("🤖 TEST COMUNICACIÓN ARDUINO - USB vs BLUETOOTH")
    print("=" * 60)
    
    # Listar puertos disponibles
    ports = serial.tools.list_ports.comports()
    print(f"\n📋 PUERTOS ENCONTRADOS:")
    for port in ports:
        print(f"   📍 {port.device}: {port.description}")
    
    # Test específicos
    results = {}
    
    # 1. Test COM12 (Arduino USB)
    results['COM12'] = test_port("COM12", "(Arduino USB)")
    
    # 2. Test COM6 (Bluetooth)
    results['COM6'] = test_port("COM6", "(Bluetooth)")
    
    # 3. Test otros puertos Bluetooth si fallan los principales
    if not results['COM6']:
        for bt_port in ['COM8', 'COM13', 'COM19']:
            print(f"\n🔄 Probando puerto alternativo {bt_port}...")
            results[bt_port] = test_port(bt_port, f"(Bluetooth Alt)")
            if results[bt_port]:
                break
    
    # Resumen
    print(f"\n📊 RESUMEN DE TESTS:")
    print("=" * 40)
    for port, success in results.items():
        status = "✅ FUNCIONA" if success else "❌ SIN RESPUESTA"
        print(f"   {port}: {status}")
    
    # Recomendación
    print(f"\n💡 RECOMENDACIÓN:")
    if results.get('COM12'):
        print("   🔌 Usar COM12 (USB) - Arduino responde correctamente")
        if any(results.values()):
            bt_working = [port for port, success in results.items() if success and 'COM' in port and port != 'COM12']
            if bt_working:
                print(f"   📱 Bluetooth funcional en: {bt_working}")
            else:
                print("   📱 Bluetooth: verificar emparejamiento y configuración")
        else:
            print("   📱 Bluetooth: verificar configuración del módulo")
    else:
        print("   ⚠️ Arduino no responde - verificar firmware y conexión")

if __name__ == "__main__":
    main()