#!/usr/bin/env python3
"""
Script simple para probar el funcionamiento de los tacómetros
"""

import serial
import time
import sys

def test_tacometers():
    try:
        # Conectar al Arduino
        arduino = serial.Serial('COM12', 115200, timeout=1)
        time.sleep(2)  # Esperar inicialización
        
        print("=== PRUEBA DE TACÓMETROS ===")
        print("Conectado al Arduino en COM12")
        print("Comandos disponibles:")
        print("  f,<speed> - FORWARD con velocidad")
        print("  s - STOP")
        print("  d - DEBUG_TACHO (ver pulsos)")
        print("  r - RESET_PULSES")
        print("  q - QUIT")
        print("================================")
        
        # Limpiar buffer
        arduino.flushInput()
        arduino.flushOutput()
        
        while True:
            # Leer datos del Arduino si están disponibles
            if arduino.in_waiting > 0:
                try:
                    line = arduino.readline().decode('utf-8').strip()
                    if line:
                        print(f"Arduino: {line}")
                except:
                    pass
            
            # Verificar entrada del usuario
            if sys.stdin.readable():
                try:
                    user_input = input().strip().lower()
                    
                    if user_input == 'q':
                        break
                    elif user_input == 's':
                        arduino.write(b'STOP\\n')
                        print("Enviado: STOP")
                    elif user_input == 'd':
                        arduino.write(b'DEBUG_TACHO\\n')
                        print("Enviado: DEBUG_TACHO")
                    elif user_input == 'r':
                        arduino.write(b'RESET_PULSES\\n')
                        print("Enviado: RESET_PULSES")
                    elif user_input.startswith('f,'):
                        try:
                            speed = int(user_input.split(',')[1])
                            command = f'FORWARD,{speed}\\n'
                            arduino.write(command.encode())
                            print(f"Enviado: FORWARD,{speed}")
                        except:
                            print("Error: usar formato f,<velocidad> (ej: f,50)")
                    else:
                        print("Comando no reconocido")
                        
                except EOFError:
                    break
                except:
                    pass
            
            time.sleep(0.1)
            
    except serial.SerialException as e:
        print(f"Error de conexión serial: {e}")
    except KeyboardInterrupt:
        print("\\nInterrumpido por usuario")
    finally:
        try:
            arduino.write(b'STOP\\n')
            arduino.close()
            print("Conexión cerrada")
        except:
            pass

if __name__ == "__main__":
    test_tacometers()
