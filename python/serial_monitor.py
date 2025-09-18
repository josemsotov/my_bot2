import serial
import time
import threading

def filtered_serial_monitor():
    """Monitor serial con filtros para leer solo mensajes importantes"""
    
    # Mensajes a filtrar (ignorar)
    FILTER_OUT = [
        'AUTO_STOP_TRIGGERED',
        'DATA,0,0,',
        'DEBUG] PWM LH: 0, RH: 0'
    ]
    
    try:
        ser = serial.Serial('COM12', 57600, timeout=1)
        time.sleep(2)
        
        print("="*60)
        print("🎯 MONITOR SERIAL FILTRADO - SISTEMA CALIBRADO PPR=52")
        print("="*60)
        print("✅ Conectado a COM12 @ 57600 baudios")
        print("\n📋 COMANDOS DISPONIBLES:")
        print("   🔍 DIAGNÓSTICO:")
        print("      D  → Ver estado de sensores")
        print("      G  → Ver PPR actual (debe ser 52)")
        print("      p  → Ping test")
        print("")
        print("   🎮 CONTROL MOTORES:")
        print("      o 0 100    → Motor derecho velocidad 100")
        print("      o 100 0    → Motor izquierdo velocidad 100") 
        print("      o 50 50    → Ambos motores velocidad 50")
        print("      o -50 -50  → Ambos motores atrás")
        print("      r          → Parar todos los motores")
        print("")
        print("   🔬 CALIBRACIÓN:")
        print("      C  → Iniciar calibración opto encoder")
        print("      S  → Parar calibración")
        print("      R  → Ver resultados calibración")
        print("")
        print("📝 Escribe comandos y presiona Enter (Ctrl+C para salir)")
        print("="*60)
        
        def read_arduino():
            """Función para leer respuestas del Arduino con filtros"""
            while True:
                try:
                    if ser.in_waiting:
                        data = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
                        if data.strip():
                            lines = data.split('\n')
                            for line in lines:
                                line = line.strip()
                                if line:
                                    # Aplicar filtros
                                    should_show = True
                                    for filter_text in FILTER_OUT:
                                        if filter_text in line:
                                            should_show = False
                                            break
                                    
                                    if should_show:
                                        print(f"📥 {line}")
                except:
                    break
        
        # Hilo para leer respuestas
        read_thread = threading.Thread(target=read_arduino, daemon=True)
        read_thread.start()
        
        # Enviar comando inicial para ver estado
        print("\n🔍 Enviando diagnóstico inicial...")
        ser.write(b'D\r\n')
        time.sleep(0.5)
        
        # Loop principal para comandos
        while True:
            try:
                cmd = input("\n📤 ").strip()
                if cmd:
                    print(f"Enviando: {cmd}")
                    ser.write((cmd + '\r\n').encode())
                    time.sleep(0.2)
            except KeyboardInterrupt:
                break
                
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if 'ser' in locals():
            ser.close()
        print("\n👋 Monitor cerrado")

if __name__ == "__main__":
    filtered_serial_monitor()