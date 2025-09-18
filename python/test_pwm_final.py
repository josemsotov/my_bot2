#!/usr/bin/env python3
"""
Test PWM Final - Prueba directa de comandos PWM
Específicamente diseñado para probar el envío exitoso de PWM a los pines
"""
import serial
import time
import sys

def test_pwm_command():
    """Prueba comando PWM directo"""
    try:
        print("🔧 Conectando a COM12...")
        ser = serial.Serial('COM12', 57600, timeout=2)
        
        print("⏱️ Esperando inicialización del Arduino...")
        time.sleep(3)  # Tiempo para que se inicie
        
        # Limpiar buffer
        ser.flushInput()
        ser.flushOutput()
        
        print("📤 Enviando comando PWM: 'o 50 0'")
        ser.write(b'o 50 0\n')
        
        print("📥 Esperando respuesta...")
        time.sleep(1)
        
        # Leer respuesta línea por línea
        response_lines = []
        for i in range(10):  # Leer hasta 10 líneas
            try:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    response_lines.append(line)
                    print(f"📋 Línea {i+1}: {line}")
                    
                    # Buscar específicamente mensajes de DEBUG PWM
                    if "DEBUG" in line and "PWM" in line:
                        print(f"✅ PWM DEBUG ENCONTRADO: {line}")
                    if "PWM_SET" in line:
                        print(f"✅ PWM SET ENCONTRADO: {line}")
                        
            except:
                break
                
        print("\n🎯 PROBANDO COMANDO STOP:")
        ser.write(b's\n')
        time.sleep(1)
        
        # Leer respuesta del stop
        for i in range(5):
            try:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    print(f"📋 Stop {i+1}: {line}")
                    if "DEBUG" in line and "PWM" in line:
                        print(f"✅ STOP PWM DEBUG: {line}")
            except:
                break
        
        ser.close()
        print("\n✅ Test completado exitosamente")
        
    except Exception as e:
        print(f"❌ Error en test PWM: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("🚀 INICIANDO TEST PWM FINAL")
    print("=" * 50)
    test_pwm_command()