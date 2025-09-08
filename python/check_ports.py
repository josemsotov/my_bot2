#!/usr/bin/env python3
"""
Script para verificar puertos COM disponibles
"""
import serial.tools.list_ports

print("=== VERIFICACIÓN DE PUERTOS COM ===")
print()

# Listar todos los puertos COM disponibles
ports = serial.tools.list_ports.comports()

if not ports:
    print("❌ No se encontraron puertos COM disponibles")
    print()
    print("POSIBLES CAUSAS:")
    print("1. Arduino no está conectado")
    print("2. Cable USB defectuoso")
    print("3. Driver del Arduino no instalado")
    print("4. Puerto COM en uso por otra aplicación")
else:
    print(f"✅ Se encontraron {len(ports)} puerto(s) COM:")
    print()
    
    for i, port in enumerate(ports, 1):
        print(f"{i}. Puerto: {port.device}")
        print(f"   Descripción: {port.description}")
        print(f"   Hardware ID: {port.hwid}")
        
        # Verificar si es un Arduino
        if any(keyword in port.description.lower() for keyword in ['arduino', 'ch340', 'cp210', 'ftdi']):
            print(f"   🎯 POSIBLE ARDUINO DETECTADO")
        
        print()

print()
print("RECOMENDACIONES:")
print("1. Si no ve ningún puerto: Verificar conexión física USB")
print("2. Si ve puertos pero no COM6: Usar el puerto mostrado arriba")
print("3. Si ve 'Dispositivo USB no reconocido': Reinstalar driver Arduino")
print("4. En Administrador de dispositivos buscar 'Puertos (COM y LPT)'")
