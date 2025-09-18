#!/usr/bin/env python3
"""
🧪 TEST DE CONEXIÓN - Arduino y Bluetooth
==========================================
Prueba sistemática de puertos USB y Bluetooth
"""

import serial
import serial.tools.list_ports
import time

def test_port_detailed(port, baud_rate=38400, timeout=3):
    """Test detallado de un puerto específico"""
    print(f"\n🔍 TESTING {port} @ {baud_rate} baudios...")
    print("-" * 50)
    
    try:
        # Verificar si el puerto existe
        available_ports = [p.device for p in serial.tools.list_ports.comports()]
        if port not in available_ports:
            print(f"❌ {port} no está disponible")
            print(f"📋 Puertos disponibles: {available_ports}")
            return False
        
        print(f"✅ {port} encontrado en sistema")
        
        # Intentar abrir puerto
        print(f"🔓 Abriendo {port}...")
        ser = serial.Serial(port, baud_rate, timeout=timeout, write_timeout=timeout)
        print(f"✅ {port} abierto exitosamente")
        
        # Limpiar buffers
        ser.flushInput()
        ser.flushOutput()
        time.sleep(0.5)
        
        # Test 1: Verificar si hay datos llegando espontáneamente
        print("📡 Verificando datos espontáneos...")
        time.sleep(1)
        if ser.in_waiting > 0:
            spontaneous_data = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"📥 Datos espontáneos: '{spontaneous_data}'")
        else:
            print("⏳ Sin datos espontáneos")
        
        # Test 2: Enviar PING y verificar respuesta
        print("📤 Enviando PING...")
        try:
            ser.write(b"PING\n")
            ser.flush()
            print("✅ PING enviado correctamente")
        except Exception as write_error:
            print(f"❌ Error enviando PING: {write_error}")
            ser.close()
            return False
        
        # Test 3: Esperar respuesta
        print("⏳ Esperando respuesta (3 segundos)...")
        response_found = False
        start_time = time.time()
        
        while time.time() - start_time < 3:
            if ser.in_waiting > 0:
                try:
                    response = ser.readline().decode('utf-8', errors='ignore').strip()
                    if response:
                        print(f"📥 RESPUESTA: '{response}'")
                        response_found = True
                        
                        # Analizar tipo de respuesta
                        if response == "READY":
                            print("🎯 Arduino respondió READY - Perfecto!")
                        elif response.startswith("DATA,"):
                            print("📊 Arduino enviando telemetría - Excelente!")
                        elif response == "ROBOT_INICIADO":
                            print("🚀 Robot iniciado correctamente!")
                        else:
                            print(f"💬 Respuesta personalizada: {response}")
                        break
                except Exception as read_error:
                    print(f"⚠️ Error leyendo respuesta: {read_error}")
            time.sleep(0.1)
        
        if not response_found:
            print("❌ Sin respuesta válida del dispositivo")
        
        # Test 4: Enviar comando simple y verificar
        print("🎮 Enviando comando TEST...")
        try:
            ser.write(b"TEST\n")
            ser.flush()
            time.sleep(0.5)
            
            if ser.in_waiting > 0:
                test_response = ser.readline().decode('utf-8', errors='ignore').strip()
                print(f"📥 Respuesta a TEST: '{test_response}'")
        except Exception as test_error:
            print(f"⚠️ Error en test de comando: {test_error}")
        
        ser.close()
        
        if response_found:
            print(f"✅ {port} FUNCIONA CORRECTAMENTE")
            return True
        else:
            print(f"⚠️ {port} abierto pero sin comunicación válida")
            return False
            
    except serial.SerialException as e:
        error_msg = str(e).lower()
        if "access is denied" in error_msg:
            print(f"❌ Acceso denegado a {port} - Puerto ocupado")
        elif "semaphore timeout" in error_msg or "write timeout" in error_msg:
            print(f"⏰ Timeout en {port} - Dispositivo no responde")
        elif "could not open port" in error_msg:
            print(f"❌ No se puede abrir {port} - Verificar conexión")
        else:
            print(f"❌ Error serial: {e}")
        return False
        
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False

def main():
    """Ejecutar tests de conexión"""
    print("🧪 DIAGNÓSTICO COMPLETO DE CONEXIONES")
    print("=" * 60)
    
    # Escanear puertos disponibles
    print("🔍 ESCANEANDO PUERTOS...")
    ports = serial.tools.list_ports.comports()
    
    if not ports:
        print("❌ No se encontraron puertos serie")
        return
    
    usb_ports = []
    bluetooth_ports = []
    
    for port in ports:
        print(f"📍 {port.device}: {port.description}")
        description = port.description.lower()
        
        if "usb" in description or "arduino" in description or "ch340" in description:
            usb_ports.append(port.device)
        elif "bluetooth" in description or "standard serial" in description:
            bluetooth_ports.append(port.device)
    
    print(f"\n📊 RESUMEN:")
    print(f"🔌 Puertos USB/Arduino: {usb_ports}")
    print(f"📱 Puertos Bluetooth: {bluetooth_ports}")
    
    # Test 1: Arduino por USB (alta prioridad)
    if usb_ports:
        print(f"\n🎯 PRIORITY TEST: Arduino USB")
        for port in usb_ports:
            success = test_port_detailed(port, 38400)
            if success:
                print(f"🏆 ARDUINO FUNCIONAL EN {port}")
                break
    else:
        print("\n⚠️ No se detectaron puertos USB/Arduino")
    
    # Test 2: Bluetooth COM6 (problema reportado)
    if "COM6" in bluetooth_ports:
        print(f"\n📱 PRIORITY TEST: Bluetooth COM6")
        test_port_detailed("COM6", 38400, 5)  # Timeout más largo para Bluetooth
    
    # Test 3: Otros puertos Bluetooth
    other_bt = [p for p in bluetooth_ports if p != "COM6"]
    if other_bt:
        print(f"\n📱 TESTING otros puertos Bluetooth...")
        for port in other_bt[:3]:  # Solo los primeros 3
            test_port_detailed(port, 38400, 3)
    
    print(f"\n✅ DIAGNÓSTICO COMPLETADO")
    print("=" * 60)

if __name__ == "__main__":
    main()