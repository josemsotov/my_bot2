#!/usr/bin/env python3
"""
🤖 INTERFACE MOTOR SIMPLE - Versión Anti-Cuelgue
=================================================
Interface simplificado para control PWM sin problemas de cuelgue
"""

import tkinter as tk
from tkinter import ttk
import serial
import threading
import time
import queue

class SimpleMotorInterface:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🤖 Control Motor Simple - Anti-Cuelgue")
        self.root.geometry("600x400")
        
        # Variables
        self.serial_port = None
        self.is_connected = False
        self.data_queue = queue.Queue()
        self.reading_thread = None
        
        # Variables para PWM
        self.pwm_lh = tk.IntVar(value=0)
        self.pwm_rh = tk.IntVar(value=0)
        
        self.setup_ui()
        
    def setup_ui(self):
        """Configurar interfaz simple"""
        
        # Frame de conexión
        conn_frame = ttk.LabelFrame(self.root, text="🔌 CONEXIÓN", padding="10")
        conn_frame.pack(fill="x", padx=10, pady=5)
        
        # Puerto y conexión
        ttk.Label(conn_frame, text="Puerto:").grid(row=0, column=0, sticky="w")
        self.port_entry = ttk.Entry(conn_frame, width=10)
        self.port_entry.insert(0, "COM12")
        self.port_entry.grid(row=0, column=1, padx=5)
        
        self.connect_btn = ttk.Button(conn_frame, text="Conectar", command=self.toggle_connection)
        self.connect_btn.grid(row=0, column=2, padx=10)
        
        self.status_label = ttk.Label(conn_frame, text="❌ Desconectado", foreground="red")
        self.status_label.grid(row=1, column=0, columnspan=3, pady=5)
        
        # Frame de control PWM
        pwm_frame = ttk.LabelFrame(self.root, text="⚡ CONTROL PWM", padding="10")
        pwm_frame.pack(fill="x", padx=10, pady=5)
        
        # Motor Izquierdo
        ttk.Label(pwm_frame, text="Motor Izquierdo (Pin 9):").grid(row=0, column=0, sticky="w")
        self.lh_scale = tk.Scale(pwm_frame, from_=0, to=255, orient="horizontal", 
                                variable=self.pwm_lh, command=self.on_pwm_change)
        self.lh_scale.grid(row=0, column=1, sticky="ew", padx=5)
        self.lh_label = ttk.Label(pwm_frame, text="0")
        self.lh_label.grid(row=0, column=2)
        
        # Motor Derecho
        ttk.Label(pwm_frame, text="Motor Derecho (Pin 6):").grid(row=1, column=0, sticky="w")
        self.rh_scale = tk.Scale(pwm_frame, from_=0, to=255, orient="horizontal", 
                                variable=self.pwm_rh, command=self.on_pwm_change)
        self.rh_scale.grid(row=1, column=1, sticky="ew", padx=5)
        self.rh_label = ttk.Label(pwm_frame, text="0")
        self.rh_label.grid(row=1, column=2)
        
        # Configurar expansión
        pwm_frame.columnconfigure(1, weight=1)
        
        # Botones de control rápido
        ctrl_frame = ttk.LabelFrame(self.root, text="🎮 CONTROL RÁPIDO", padding="10")
        ctrl_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(ctrl_frame, text="🛑 STOP", command=self.stop_motors).pack(side="left", padx=5)
        ttk.Button(ctrl_frame, text="⬆️ Adelante", command=lambda: self.set_both(100)).pack(side="left", padx=5)
        ttk.Button(ctrl_frame, text="⬇️ Atrás", command=lambda: self.set_both(50)).pack(side="left", padx=5)
        ttk.Button(ctrl_frame, text="🔧 Test 128", command=lambda: self.set_both(128)).pack(side="left", padx=5)
        
        # Log
        log_frame = ttk.LabelFrame(self.root, text="📝 LOG", padding="10")
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.log_text = tk.Text(log_frame, height=8)
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")
        
        # Iniciar procesamiento de datos
        self.process_data()
    
    def log(self, message):
        """Agregar mensaje al log"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        print(f"[{timestamp}] {message}")
    
    def toggle_connection(self):
        """Conectar/desconectar"""
        if self.is_connected:
            self.disconnect()
        else:
            self.connect()
    
    def connect(self):
        """Conectar al puerto serie"""
        port = self.port_entry.get()
        try:
            self.log(f"Conectando a {port}...")
            self.serial_port = serial.Serial(port, 38400, timeout=1, write_timeout=1)
            
            # Limpiar buffers
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            time.sleep(0.5)
            
            # Enviar modo abierto
            self.serial_port.write(b"OPEN_LOOP\n")
            self.serial_port.flush()
            
            self.is_connected = True
            self.connect_btn.config(text="Desconectar")
            self.status_label.config(text="✅ Conectado", foreground="green")
            
            # Iniciar hilo de lectura
            self.reading_thread = threading.Thread(target=self.read_data, daemon=True)
            self.reading_thread.start()
            
            self.log(f"✅ Conectado a {port}")
            
        except Exception as e:
            self.log(f"❌ Error conectando: {e}")
    
    def disconnect(self):
        """Desconectar"""
        try:
            self.is_connected = False
            
            if self.serial_port and self.serial_port.is_open:
                # Parar motores antes de desconectar
                self.serial_port.write(b"STOP\n")
                self.serial_port.flush()
                time.sleep(0.1)
                self.serial_port.close()
            
            self.connect_btn.config(text="Conectar")
            self.status_label.config(text="❌ Desconectado", foreground="red")
            self.log("❌ Desconectado")
            
        except Exception as e:
            self.log(f"⚠️ Error desconectando: {e}")
    
    def read_data(self):
        """Hilo de lectura de datos"""
        while self.is_connected and self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.data_queue.put(line)
            except Exception as e:
                self.data_queue.put(f"ERROR: {e}")
                break
            time.sleep(0.1)
    
    def process_data(self):
        """Procesar datos recibidos"""
        try:
            while not self.data_queue.empty():
                data = self.data_queue.get_nowait()
                if data.startswith("ERROR"):
                    self.log(data)
                elif data.startswith("DATA,"):
                    # Procesar telemetría - mostrar solo PWM
                    parts = data.split(',')
                    if len(parts) >= 3:
                        pwm_lh = parts[1]
                        pwm_rh = parts[2]
                        self.log(f"📊 PWM: LH={pwm_lh}, RH={pwm_rh}")
                else:
                    self.log(f"📡 {data}")
        except:
            pass
        
        # Programar siguiente procesamiento
        self.root.after(100, self.process_data)
    
    def send_command(self, command):
        """Enviar comando al Arduino"""
        if not self.is_connected or not self.serial_port:
            self.log("❌ No conectado")
            return
        
        try:
            cmd_bytes = f"{command}\n".encode('utf-8')
            self.serial_port.write(cmd_bytes)
            self.serial_port.flush()
            self.log(f"📤 Enviado: {command}")
        except Exception as e:
            self.log(f"❌ Error enviando: {e}")
    
    def on_pwm_change(self, value=None):
        """Callback cuando cambian los sliders PWM"""
        if not self.is_connected:
            return
        
        lh = self.pwm_lh.get()
        rh = self.pwm_rh.get()
        
        # Actualizar etiquetas
        self.lh_label.config(text=str(lh))
        self.rh_label.config(text=str(rh))
        
        # Enviar comando
        command = f"ANALOG_SPEED,{lh},{rh}"
        self.send_command(command)
    
    def stop_motors(self):
        """Parar motores"""
        self.pwm_lh.set(0)
        self.pwm_rh.set(0)
        self.send_command("STOP")
    
    def set_both(self, value):
        """Configurar ambos motores al mismo valor"""
        self.pwm_lh.set(value)
        self.pwm_rh.set(value)
        # on_pwm_change se llamará automáticamente
    
    def run(self):
        """Ejecutar aplicación"""
        try:
            self.log("🚀 Interface Motor Simple iniciado")
            self.log("📋 Configuración: 38400 baudios, control PWM directo")
            self.root.mainloop()
        except KeyboardInterrupt:
            self.log("🛑 Interrupción por teclado")
        finally:
            if self.is_connected:
                self.disconnect()
            self.log("👋 Aplicación terminada")

if __name__ == "__main__":
    app = SimpleMotorInterface()
    app.run()