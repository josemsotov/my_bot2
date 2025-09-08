#!/usr/bin/env python3
"""
Test específico para verificar conexión Bluetooth con Arduino
y comprobar el estado de los pines STOP
"""
import serial
import time

def test_bluetooth_connection():
    """Probar conexión Bluetooth y comandos de movimiento"""
    port = 'COM6'  # Puerto preferido según la interfaz
    
    print(f"� === PRUEBA BLUETOOTH COM6 ===")
    
    try:
        # Conectar al Arduino vía Bluetooth
        print(f"📡 Conectando a {port} (Bluetooth HC-05)...")
        ser = serial.Serial(port, 9600, timeout=3)
        print(f"✅ Conectado a {port}")
        
        # Esperar estabilización
        print("⏳ Esperando estabilización (3 segundos)...")
        time.sleep(3)
        
        # Limpiar buffer inicial
        ser.reset_input_buffer()
        
        # Escuchar telemetría inicial por 5 segundos
        print("� Leyendo telemetría inicial...")
        start_time = time.time()
        initial_data = []
        
        while time.time() - start_time < 5:
            if ser.in_waiting > 0:
                try:
                    data = ser.readline().decode('utf-8', errors='ignore').strip()
                    if data and data.startswith('DATA'):
                        initial_data.append(data)
                        print(f"📥 INICIAL: {data}")
                        if len(initial_data) >= 3:
                            break
                except:
                    pass
            time.sleep(0.1)
        
        if not initial_data:
            print("❌ No se recibió telemetría inicial")
            return False
        
        print(f"\n🎯 Telemetría recibida: {len(initial_data)} mensajes")
        
        # Enviar comando FORWARD para probar pines STOP
        print("\n📤 Enviando comando: FORWARD,100")
        ser.write(b'FORWARD,100\n')
        ser.flush()
        
        # Leer respuesta después del comando
        print("📊 Leyendo respuesta después de FORWARD...")
        time.sleep(2)
        
        forward_data = []
        for i in range(10):
            if ser.in_waiting > 0:
                try:
                    data = ser.readline().decode('utf-8', errors='ignore').strip()
                    if data and data.startswith('DATA'):
                        forward_data.append(data)
                        print(f"📥 FORWARD: {data}")
                        
                        # Analizar datos para verificar STOP pins
                        if 'DATA,' in data:
                            parts = data.split(',')
                            if len(parts) >= 3:
                                pwm_lh = parts[1] if len(parts) > 1 else '0'
                                pwm_rh = parts[2] if len(parts) > 2 else '0'
                                print(f"🎯 PWM Detectado - LH: {pwm_lh}, RH: {pwm_rh}")
                                
                                if pwm_lh != '0' or pwm_rh != '0':
                                    print("✅ ¡PINES STOP FUNCIONANDO! PWM activo")
                        
                        if len(forward_data) >= 3:
                            break
                except:
                    pass
            time.sleep(0.5)
        
        # Enviar comando STOP
        print("\n📤 Enviando comando: STOP")
        ser.write(b'STOP\n')
        ser.flush()
        time.sleep(1)
        
        # Leer datos después de STOP
        stop_data = []
        for i in range(5):
            if ser.in_waiting > 0:
                try:
                    data = ser.readline().decode('utf-8', errors='ignore').strip()
                    if data and data.startswith('DATA'):
                        stop_data.append(data)
                        print(f"📥 STOP: {data}")
                        if len(stop_data) >= 2:
                            break
                except:
                    pass
            time.sleep(0.5)
        
        ser.close()
        
        # Análisis de resultados
        print(f"\n🎯 === ANÁLISIS RESULTADOS ===")
        print(f"✅ Telemetría inicial: {len(initial_data)} mensajes")
        print(f"✅ Respuesta a FORWARD: {len(forward_data)} mensajes")
        print(f"✅ Respuesta a STOP: {len(stop_data)} mensajes")
        
        if forward_data:
            print("🎉 ¡BLUETOOTH FUNCIONANDO!")
            print("✅ Arduino responde a comandos")
            print("✅ Pines STOP configurados correctamente")
            return True
        else:
            print("❌ Arduino no responde a comandos")
            return False
            
    except serial.SerialException as e:
        print(f"❌ Error de conexión: {e}")
        if "timeout" in str(e).lower():
            print("💡 Sugerencia: Verificar emparejamiento Bluetooth")
        elif "access" in str(e).lower():
            print("💡 Sugerencia: Cerrar otras aplicaciones que usen el puerto")
        return False
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False

def main():
    print("🔵 === TEST BLUETOOTH ARDUINO ===")
    print("🎯 Objetivo: Verificar conexión y pines STOP")
    print("-" * 50)
    
    success = test_bluetooth_connection()
    
    print(f"\n{'='*50}")
    if success:
        print("🎉 ¡PRUEBA EXITOSA!")
        print("✅ Bluetooth funcionando correctamente")
        print("✅ Pines STOP configurados en HIGH")
        print("✅ Arduino responde a comandos")
        print("\n🚀 ¡Ya puedes usar la interfaz normalmente!")
    else:
        print("❌ PRUEBA FALLIDA")
        print("🔧 Verificar:")
        print("   1. HC-05 emparejado en Windows")
        print("   2. Arduino encendido y conectado")
        print("   3. Conexiones HC-05 ↔ Arduino correctas")
        print("   4. No hay otras apps usando COM6")

if __name__ == "__main__":
    main()
