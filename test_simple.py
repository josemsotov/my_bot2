#!/usr/bin/env python3
"""
Script simple para probar comunicación con Arduino
"""
import serial
import serial.tools.list_ports
import time

def test_port(port_name, baud=9600):
    """Probar un puerto específico"""
    print(f"\n🔍 Probando {port_name}...")
    try:
        ser = serial.Serial(port_name, baud, timeout=2)
        print(f"✅ {port_name} conectado")
        
        # Esperar datos
        time.sleep(2)
        
        # Verificar datos
        for i in range(5):
            if ser.in_waiting > 0:
                try:
                    data = ser.readline().decode().strip()
                    if data:
                        print(f"📥 {port_name}: {data}")
                        ser.close()
                        return True
                except:
                    pass
            time.sleep(1)
        
        print(f"⏰ {port_name}: Sin datos")
        ser.close()
        return False
        
    except Exception as e:
        print(f"❌ {port_name}: {e}")
        return False

def main():
    print("🔍 === BÚSQUEDA ARDUINO ACTIVO ===")
    
    # Listar puertos disponibles
    ports = list(serial.tools.list_ports.comports())
    print(f"\n📋 Puertos encontrados: {len(ports)}")
    
    working_ports = []
    
    for port in ports:
        port_name = port.device
        description = port.description
        print(f"📍 {port_name}: {description}")
        
        # Intentar conectar solo a puertos que parecen útiles
        if any(keyword in description.lower() for keyword in ['usb', 'serial', 'bluetooth', 'arduino']):
            if test_port(port_name):
                working_ports.append(port_name)
    
    print(f"\n🎯 === RESULTADOS ===")
    if working_ports:
        print(f"✅ Puertos que funcionan: {working_ports}")
        print("🎉 ¡Arduino encontrado y comunicando!")
    else:
        print("❌ Ningún puerto responde")
        print("🔧 Verificar:")
        print("   1. Arduino conectado por USB")
        print("   2. Firmware cargado correctamente")
        print("   3. No hay otros programas usando el puerto")

if __name__ == "__main__":
    main()
