import serial
import time

# Conectar directamente al Bluetooth
try:
    ser = serial.Serial('COM6', 9600, timeout=1)
    print("Conectado a COM6")
    
    # Enviar algunos comandos y ver las respuestas
    print("\nEnviando comando FORWARD...")
    ser.write(b"FORWARD\n")
    time.sleep(0.5)
    
    print("\nLeyendo respuestas por 10 segundos...")
    start_time = time.time()
    
    while time.time() - start_time < 10:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"Recibido: '{line}'")
            
            # Analizar líneas DATA específicamente
            if line.startswith("DATA,"):
                parts = line.split(',')
                print(f"  -> Partes DATA: {parts}")
                print(f"  -> Número de partes: {len(parts)}")
                if len(parts) >= 4:
                    print(f"  -> PWM_LH: {parts[1]}, PWM_RH: {parts[2]}")
        
        time.sleep(0.1)
    
    ser.close()
    print("\nPrueba completada")
    
except Exception as e:
    print(f"Error: {e}")
