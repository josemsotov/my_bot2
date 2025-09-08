#!/usr/bin/env python3
"""
Script para configurar módulo HC-05 Bluetooth
"""
import serial
import time

def configure_hc05(port='COM4'):
    """Configurar módulo HC-05 para comunicación con Arduino"""
    print(f"🔧 === CONFIGURANDO HC-05 EN {port} ===")
    
    try:
        # Conectar al HC-05
        ser = serial.Serial(port, 38400, timeout=2)  # HC-05 suele usar 38400 en modo AT
        print(f"✅ Conectado a {port} a 38400 baudios (modo AT)")
        time.sleep(1)
        
        # Comando AT básico
        print("📤 Enviando: AT")
        ser.write(b'AT\r\n')
        time.sleep(1)
        if ser.in_waiting > 0:
            response = ser.readline().decode().strip()
            print(f"📥 Respuesta: {response}")
        
        # Verificar nombre
        print("📤 Enviando: AT+NAME?")
        ser.write(b'AT+NAME?\r\n')
        time.sleep(1)
        if ser.in_waiting > 0:
            response = ser.readline().decode().strip()
            print(f"📥 Nombre actual: {response}")
        
        # Configurar baudios a 9600
        print("📤 Configurando baudios a 9600...")
        ser.write(b'AT+UART=9600,0,0\r\n')
        time.sleep(1)
        if ser.in_waiting > 0:
            response = ser.readline().decode().strip()
            print(f"📥 Respuesta baudios: {response}")
        
        # Verificar estado
        print("📤 Verificando estado...")
        ser.write(b'AT+STATE?\r\n')
        time.sleep(1)
        if ser.in_waiting > 0:
            response = ser.readline().decode().strip()
            print(f"📥 Estado: {response}")
            
        ser.close()
        print("✅ Configuración HC-05 completada")
        return True
        
    except Exception as e:
        print(f"❌ Error configurando HC-05: {e}")
        return False

def test_data_mode(port='COM4'):
    """Probar HC-05 en modo datos (9600 baudios)"""
    print(f"\n🔍 === PROBANDO MODO DATOS EN {port} ===")
    
    try:
        # Conectar a 9600 baudios (modo datos)
        ser = serial.Serial(port, 9600, timeout=2)
        print(f"✅ Conectado a {port} a 9600 baudios (modo datos)")
        time.sleep(2)
        
        # Escuchar datos del Arduino
        print("📡 Escuchando datos del Arduino por 10 segundos...")
        start_time = time.time()
        data_count = 0
        
        while time.time() - start_time < 10:
            if ser.in_waiting > 0:
                try:
                    data = ser.readline().decode('utf-8', errors='ignore').strip()
                    if data:
                        data_count += 1
                        print(f"📥 DATOS #{data_count}: {data}")
                        if data_count >= 5:  # Parar después de 5 mensajes
                            break
                except Exception as e:
                    print(f"⚠️ Error leyendo: {e}")
            time.sleep(0.1)
        
        if data_count == 0:
            print("❌ No se recibieron datos del Arduino")
        else:
            print(f"✅ Se recibieron {data_count} mensajes del Arduino")
            
        ser.close()
        return data_count > 0
        
    except Exception as e:
        print(f"❌ Error en modo datos: {e}")
        return False

def main():
    print("🔵 === CONFIGURACIÓN Y PRUEBA HC-05 ===")
    
    # Primero intentar configurar en modo AT
    print("\n🔧 PASO 1: Configuración HC-05")
    configure_hc05('COM4')
    
    # Esperar un momento para que el módulo se reinicie
    print("\n⏳ Esperando reinicio del módulo...")
    time.sleep(3)
    
    # Probar en modo datos
    print("\n🔍 PASO 2: Prueba modo datos")
    success = test_data_mode('COM4')
    
    if success:
        print("\n🎉 ¡HC-05 CONFIGURADO CORRECTAMENTE!")
        print("✅ El módulo está recibiendo datos del Arduino")
    else:
        print("\n❌ PROBLEMA PERSISTENTE")
        print("🔧 Verificar:")
        print("   1. Conexiones físicas HC-05 ↔ Arduino")
        print("   2. Arduino cargado con firmware correcto")
        print("   3. HC-05 emparejado en Windows")

if __name__ == "__main__":
    main()
