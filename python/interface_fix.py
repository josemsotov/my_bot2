#!/usr/bin/env python3
"""
🤖 INTERFAZ MOTOR CONTROL V4.0 - BLUETOOTH EDITION
==================================================

CONFIGURACIÓN ROBOT:
- Arduino Uno con firmware sincronizado a 38400 baudios
- PWM pins 9 (SPEED_LH), 6 (SPEED_RH) - Velocidad 0-255  
- Bluetooth: Bidireccional por puerto único
- Watchdog deshabilitado para pruebas

PUERTOS BLUETOOTH DISPONIBLES:
📱 INCOMING (Recibir): COM6, COM8, COM13, COM19
📤 OUTGOING (Enviar): COM9, COM4

USO:
1. Conectar Arduino por USB (verificar puerto serie) 
2. Para Bluetooth: usar puertos INCOMING (recomendado COM6)
3. Configurar 38400 baudios siempre
4. Test conexión antes de operar
"""

import tkinter as tk
from tkinter import ttk
import serial
import serial.tools.list_ports
import threading
import time
import queue
import traceback

class RobotInterface:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🤖 ROBOT CONTROL - Motor Interface v4.0")
        self.root.geometry("900x700")
        
        # Variables de conexión
        self.serial_port = None
        self.is_connected = False
        self.reading_thread = None
        self.data_queue = queue.Queue()
        self.data_lock = threading.Lock()
        
        # Variables de interfaz
        self.connection_status = tk.StringVar(value="Estado: Desconectado")
        self.left_speed_var = tk.IntVar(value=0)
        self.right_speed_var = tk.IntVar(value=0)
        
        # Variables de telemetría
        self.telemetry_data = {
            'temperatura': '0.0',
            'tension': '0.0',
            'corriente': '0.0',
            'velocidad_izq': '0',
            'velocidad_der': '0',
            'tacho_izq': '0',
            'tacho_der': '0'
        }
        
        self.setup_ui()
        self.refresh_ports()
        self.start_ui_update_thread()
        
    def setup_ui(self):
        """Configurar interfaz de usuario"""
        
        # === FRAME PRINCIPAL DE CONEXIÓN ===
        connection_frame = ttk.LabelFrame(self.root, text="🔌 CONEXIÓN", padding="10")
        connection_frame.pack(fill="x", padx=10, pady=5)
        
        # Fila 1: Puertos y Baudrate
        ttk.Label(connection_frame, text="Puerto:").grid(row=0, column=0, sticky="w")
        self.port_combobox = ttk.Combobox(connection_frame, width=12)
        self.port_combobox.grid(row=0, column=1, padx=(5,10), sticky="w")
        
        ttk.Label(connection_frame, text="Baudrate:").grid(row=0, column=2, sticky="w")
        self.baud_rate_combobox = ttk.Combobox(connection_frame, 
                                               values=["38400", "115200", "9600", "57600"], 
                                               width=10)
        self.baud_rate_combobox.set("38400")  # Default a 38400
        self.baud_rate_combobox.grid(row=0, column=3, padx=(5,10), sticky="w")
        
        # Fila 2: Botones de conexión
        self.connect_button = ttk.Button(connection_frame, text="Conectar", 
                                       command=self.toggle_connection)
        self.connect_button.grid(row=1, column=0, columnspan=2, pady=5, sticky="ew")
        
        ttk.Button(connection_frame, text="🔄 Actualizar Puertos", 
                  command=self.refresh_ports).grid(row=1, column=2, columnspan=2, 
                                                   pady=5, padx=(10,0), sticky="ew")
        
        # Fila 3: Tests específicos
        ttk.Button(connection_frame, text="🧪 Test COM6", 
                  command=self.test_com6_connection).grid(row=2, column=0, columnspan=2, 
                                                          pady=5, sticky="ew")
        
        ttk.Button(connection_frame, text="🔗 Conectar Directo", 
                  command=self.direct_connection).grid(row=2, column=2, columnspan=2, 
                                                       pady=5, padx=(10,0), sticky="ew")
        
        # Estado de conexión
        ttk.Label(connection_frame, textvariable=self.connection_status, 
                 foreground="blue").grid(row=3, column=0, columnspan=4, pady=5)
        
        # === FRAME DE CONTROL MANUAL ===
        control_frame = ttk.LabelFrame(self.root, text="🎮 CONTROL MANUAL", padding="10")
        control_frame.pack(fill="x", padx=10, pady=5)
        
        # Control de velocidad izquierda
        ttk.Label(control_frame, text="Motor Izquierdo (Pin 9):").grid(row=0, column=0, sticky="w")
        self.left_scale = tk.Scale(control_frame, from_=-255, to=255, 
                                  orient="horizontal", variable=self.left_speed_var,
                                  command=self.update_motor_speeds)
        self.left_scale.grid(row=0, column=1, columnspan=2, sticky="ew", padx=5)
        self.left_speed_label = ttk.Label(control_frame, text="0")
        self.left_speed_label.grid(row=0, column=3)
        
        # Control de velocidad derecha  
        ttk.Label(control_frame, text="Motor Derecho (Pin 6):").grid(row=1, column=0, sticky="w")
        self.right_scale = tk.Scale(control_frame, from_=-255, to=255, 
                                   orient="horizontal", variable=self.right_speed_var,
                                   command=self.update_motor_speeds)
        self.right_scale.grid(row=1, column=1, columnspan=2, sticky="ew", padx=5)
        self.right_speed_label = ttk.Label(control_frame, text="0")
        self.right_speed_label.grid(row=1, column=3)
        
        # Botones de emergencia
        emergency_frame = ttk.Frame(control_frame)
        emergency_frame.grid(row=2, column=0, columnspan=4, pady=10)
        
        ttk.Button(emergency_frame, text="🛑 PARAR TODO", 
                  command=self.emergency_stop).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="⬆️ ADELANTE", 
                  command=lambda: self.quick_move(100, 100)).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="⬇️ ATRÁS", 
                  command=lambda: self.quick_move(-100, -100)).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="⬅️ IZQUIERDA", 
                  command=lambda: self.quick_move(-50, 50)).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="➡️ DERECHA", 
                  command=lambda: self.quick_move(50, -50)).pack(side="left", padx=5)
        
        # === FRAME DE TELEMETRÍA ===
        telemetry_frame = ttk.LabelFrame(self.root, text="📊 TELEMETRÍA", padding="10")
        telemetry_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Datos del sistema
        self.telemetry_labels = {}
        telemetry_items = [
            ("🌡️ Temperatura:", "temperatura", "°C"),
            ("⚡ Tensión:", "tension", "V"),
            ("🔋 Corriente:", "corriente", "A"),
            ("🏁 Vel. Izq:", "velocidad_izq", "PWM"),
            ("🏁 Vel. Der:", "velocidad_der", "PWM"),
            ("⚙️ Tacho Izq:", "tacho_izq", "pulsos"),
            ("⚙️ Tacho Der:", "tacho_der", "pulsos")
        ]
        
        for i, (label_text, key, unit) in enumerate(telemetry_items):
            ttk.Label(telemetry_frame, text=label_text).grid(row=i//2, column=(i%2)*3, sticky="w", pady=2)
            value_label = ttk.Label(telemetry_frame, text="0.0", foreground="green")
            value_label.grid(row=i//2, column=(i%2)*3+1, sticky="w", padx=(5,2))
            ttk.Label(telemetry_frame, text=unit).grid(row=i//2, column=(i%2)*3+2, sticky="w")
            self.telemetry_labels[key] = value_label
        
        # Log de comunicación
        log_frame = ttk.LabelFrame(telemetry_frame, text="📝 LOG DE COMUNICACIÓN")
        log_frame.grid(row=4, column=0, columnspan=6, sticky="ew", pady=10)
        
        self.log_text = tk.Text(log_frame, height=8, width=80)
        log_scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scrollbar.pack(side="right", fill="y")
        
        # Configurar pesos de las columnas
        control_frame.columnconfigure(1, weight=1)
        telemetry_frame.columnconfigure(1, weight=1)
        telemetry_frame.columnconfigure(4, weight=1)
    
    def log_message(self, message):
        """Agregar mensaje al log con timestamp"""
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
        # Mantener solo las últimas 100 líneas
        lines = self.log_text.get("1.0", tk.END).split('\n')
        if len(lines) > 100:
            self.log_text.delete("1.0", f"{len(lines)-100}.0")
    
    def refresh_ports(self):
        """Actualizar lista de puertos disponibles"""
        print("🔍 ESCANEANDO PUERTOS SERIE...")
        print("=" * 50)
        
        ports = serial.tools.list_ports.comports()
        if not ports:
            self.port_combobox['values'] = []
            self.connection_status.set("Estado: ❌ No hay puertos serie disponibles")
            print("❌ NO SE ENCONTRARON PUERTOS SERIE")
            return
        
        port_list = []
        bluetooth_ports = []
        arduino_ports = []
        
        for port in ports:
            port_list.append(port.device)
            description = port.description.lower()
            
            print(f"📍 {port.device}: {port.description}")
            if port.hwid:
                print(f"   📋 HWID: {port.hwid}")
            
            # Identificar Bluetooth
            if any(bt_keyword in description for bt_keyword in ['bluetooth', 'bt', 'standard']):
                bluetooth_ports.append(port.device)
                print(f"   📱 BLUETOOTH DETECTADO")
            
            # Identificar Arduino
            elif any(arduino_keyword in description for arduino_keyword in 
                    ['arduino', 'ch340', 'cp210', 'ftdi', 'usb-serial']):
                arduino_ports.append(port.device)
                print(f"   🎯 ARDUINO DETECTADO")
        
        # Ordenar: Bluetooth primero, luego Arduino, luego otros
        sorted_ports = bluetooth_ports + arduino_ports + [p for p in port_list 
                                                          if p not in bluetooth_ports + arduino_ports]
        
        self.port_combobox['values'] = sorted_ports
        if sorted_ports:
            # Auto-seleccionar COM6 si está disponible, sino el primero
            if 'COM6' in sorted_ports:
                self.port_combobox.set('COM6')
                print("✅ AUTO-SELECCIONADO: COM6 (Bluetooth preferido)")
            else:
                self.port_combobox.set(sorted_ports[0])
                print(f"✅ AUTO-SELECCIONADO: {sorted_ports[0]}")
        
        print(f"\n📊 RESUMEN:")
        print(f"   📱 Bluetooth: {bluetooth_ports}")
        print(f"   🎯 Arduino: {arduino_ports}")
        print(f"   📋 Total: {len(port_list)} puertos")
        print("=" * 50)
        
        self.connection_status.set(f"Estado: ✅ {len(port_list)} puerto(s) encontrado(s)")
    
    def toggle_connection(self):
        """Conectar o desconectar del puerto seleccionado"""
        if self.is_connected:
            self.disconnect()
            return
        
        port = self.port_combobox.get()
        baud_rate = self.baud_rate_combobox.get()
        if not port or not baud_rate:
            self.connection_status.set("Estado: Seleccione puerto y velocidad")
            return

        try:
            self.connection_status.set(f"Estado: Conectando a {port} @ {baud_rate}...")
            self.root.update_idletasks()

            # Conexión con timeout corto para evitar cuelgues
            self.serial_port = serial.Serial(port, int(baud_rate), timeout=2, write_timeout=2)
            
            # Limpiar buffers
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            time.sleep(0.3)
            
            # Test de comunicación simple
            success = False
            print(f"[CONEXIÓN] Intentando conectar a {port}...")
            
            for attempt in range(2):  # Solo 2 intentos para evitar cuelgues
                print(f"[CONEXIÓN] Intento {attempt + 1}/2...")
                self.connection_status.set(f"Estado: Intento {attempt + 1}/2 en {port}...")
                self.root.update_idletasks()
                
                try:
                    # Enviar PING
                    self.serial_port.write(b"PING\n")
                    self.serial_port.flush()
                    time.sleep(0.2)
                    
                    # Leer respuesta con timeout estricto
                    response_timeout = time.time() + 1.5
                    while time.time() < response_timeout:
                        if self.serial_port.in_waiting > 0:
                            try:
                                response = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                                print(f"[CONEXIÓN] Respuesta: '{response}'")
                                
                                if response == "READY":
                                    print("[CONEXIÓN] ✅ READY recibido!")
                                    success = True
                                    break
                                elif response.startswith("DATA,"):
                                    print("[CONEXIÓN] ✅ Arduino enviando datos - conexión exitosa")
                                    success = True
                                    break
                                elif response and len(response) > 0:
                                    print(f"[CONEXIÓN] Respuesta válida recibida: {response}")
                                    success = True
                                    break
                            except Exception as read_error:
                                print(f"[CONEXIÓN] Error de lectura: {read_error}")
                        time.sleep(0.1)
                    
                except Exception as write_error:
                    print(f"[CONEXIÓN] Error de escritura: {write_error}")
                    self.connection_status.set(f"Estado: Error en intento {attempt + 1}")
                    self.root.update_idletasks()
                
                if success:
                    break
                    
                # Limpiar buffer antes del siguiente intento
                self.serial_port.flushInput()
                time.sleep(0.5)

            if success:
                self.is_connected = True
                self.connect_button.config(text="Desconectar")
                self.connection_status.set(f"Estado: ✅ Conectado a {port}")
                print(f"[CONEXIÓN] ✅ Conexión exitosa a {port}")
                
                # Iniciar hilo de lectura
                self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                self.reading_thread.start()
                
                self.log_message(f"✅ Conectado a {port} @ {baud_rate}")
            else:
                self.connection_status.set(f"Estado: ⚠️ Sin respuesta válida de {port}")
                print(f"[CONEXIÓN] ❌ Sin respuesta válida de {port}")
                if self.serial_port and self.serial_port.is_open:
                    self.serial_port.close()
                self.log_message(f"❌ Sin respuesta de {port}")

        except serial.SerialException as e:
            error_msg = str(e).lower()
            if "access is denied" in error_msg:
                final_msg = f"❌ Acceso denegado a {port}. Cierre Arduino IDE o monitor serie"
            elif "semaphore timeout" in error_msg:
                final_msg = f"⚠️ Timeout en {port}. Arduino ocupado o cable malo"
            elif "cannot find" in error_msg or "could not open port" in error_msg:
                final_msg = f"❌ Puerto {port} no encontrado. Verifique conexión USB"
            else:
                final_msg = f"❌ Error en {port}: {str(e)}"
            
            print(f"[CONEXIÓN] {final_msg}")
            self.connection_status.set(f"Estado: {final_msg}")
            self.log_message(final_msg)
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

        except Exception as e:
            error_msg = f"❌ Error inesperado: {str(e)}"
            print(f"[CONEXIÓN] {error_msg}")
            self.connection_status.set(f"Estado: {error_msg}")
            self.log_message(error_msg)

    def test_com6_connection(self):
        """Test específico para COM6 con diagnóstico detallado"""
        port = "COM6"
        baud_rate = "38400"
        
        self.connection_status.set(f"Estado: Probando {port} @ {baud_rate}...")
        self.root.update_idletasks()
        
        test_serial = None
        try:
            # Verificar si el puerto existe
            available_ports = [port.device for port in serial.tools.list_ports.comports()]
            if port not in available_ports:
                self.connection_status.set(f"❌ {port} no disponible. Puertos: {', '.join(available_ports)}")
                return
                
            self.connection_status.set(f"Estado: {port} encontrado, intentando conectar...")
            self.root.update_idletasks()
            
            # Abrir puerto con timeout corto
            test_serial = serial.Serial(port, int(baud_rate), timeout=2, write_timeout=2)
            
            self.connection_status.set(f"Estado: {port} abierto, probando comunicación...")
            self.root.update_idletasks()
            
            # Limpiar buffers y enviar PING
            test_serial.flushInput()
            test_serial.flushOutput()
            time.sleep(0.5)
            
            success = False
            for attempt in range(3):
                self.connection_status.set(f"Estado: Test {attempt+1}/3 en {port}...")
                self.root.update_idletasks()
                
                try:
                    test_serial.write(b"PING\n")
                    test_serial.flush()
                    time.sleep(0.3)
                    
                    response_found = False
                    timeout_time = time.time() + 2.0
                    while time.time() < timeout_time and not response_found:
                        if test_serial.in_waiting > 0:
                            try:
                                response = test_serial.readline().decode('utf-8', errors='ignore').strip()
                                self.connection_status.set(f"Estado: Respuesta: '{response}'")
                                self.root.update_idletasks()
                                
                                if response == "READY" or response.startswith("DATA,") or response == "ROBOT_INICIADO":
                                    success = True
                                    response_found = True
                                    break
                            except:
                                pass
                        time.sleep(0.1)
                    
                    if response_found:
                        break
                        
                except Exception as e:
                    self.connection_status.set(f"Estado: Error en intento #{attempt+1}: {str(e)}")
                    self.root.update_idletasks()
                
                time.sleep(0.5)
            
            if test_serial:
                test_serial.close()
            
            if success:
                self.connection_status.set(f"✅ {port} funciona! Puede usar 'Conectar'")
                self.port_combobox.set(port)
                self.log_message(f"✅ Test exitoso en {port}")
            else:
                self.connection_status.set(f"⚠️ {port} abierto pero sin respuesta válida del Arduino")
                self.log_message(f"⚠️ {port} sin respuesta Arduino")
                
        except Exception as e:
            if test_serial:
                test_serial.close()
            error_msg = f"❌ Error en test {port}: {str(e)}"
            self.connection_status.set(error_msg)
            self.log_message(error_msg)

    def direct_connection(self):
        """Conexión directa sin tests previos"""
        if self.is_connected:
            self.disconnect()
            return
        
        port = self.port_combobox.get()
        baud_rate = self.baud_rate_combobox.get()
        if not port or not baud_rate:
            self.connection_status.set("Estado: Seleccione puerto y velocidad")
            return

        try:
            self.connection_status.set(f"Estado: Conectando directamente a {port}...")
            self.root.update_idletasks()

            # Conexión directa sin tests
            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3, write_timeout=3)
            
            # Pausa breve para estabilización
            time.sleep(1)
            
            # Limpiar buffers
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            
            # Marcar como conectado inmediatamente
            self.is_connected = True
            self.connect_button.config(text="Desconectar")
            self.connection_status.set(f"Estado: ✅ Conectado directamente a {port}")
            
            # Iniciar hilo de lectura
            self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.reading_thread.start()
            
            self.log_message(f"✅ Conexión directa a {port} @ {baud_rate}")
            print(f"[CONEXIÓN DIRECTA] ✅ Conectado a {port}")
            
        except Exception as e:
            error_msg = f"❌ Error conexión directa: {str(e)}"
            self.connection_status.set(f"Estado: {error_msg}")
            self.log_message(error_msg)
            print(f"[CONEXIÓN DIRECTA] {error_msg}")

    def disconnect(self):
        """Desconectar del puerto serie"""
        try:
            self.is_connected = False
            
            if self.serial_port and self.serial_port.is_open:
                # Enviar comando de parada antes de desconectar
                try:
                    self.serial_port.write(b"STOP\n")
                    self.serial_port.flush()
                    time.sleep(0.1)
                except:
                    pass  # Ignorar errores al enviar STOP
                
                self.serial_port.close()
                
            self.connect_button.config(text="Conectar")
            self.connection_status.set("Estado: Desconectado")
            self.log_message("❌ Desconectado")
            print("[DESCONEXIÓN] ✅ Desconectado correctamente")
            
        except Exception as e:
            error_msg = f"Error al desconectar: {str(e)}"
            self.connection_status.set(f"Estado: {error_msg}")
            self.log_message(error_msg)
            print(f"[DESCONEXIÓN] ❌ {error_msg}")

    def safe_int(self, value, default=0):
        """Conversión segura a entero"""
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return default

    def safe_float(self, value, default=0.0):
        """Conversión segura a float"""
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    def read_serial_data(self):
        """Hilo para leer datos serie de forma continua"""
        print("[LECTURA] 🔄 Hilo de lectura iniciado")
        
        while self.is_connected and self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        with self.data_lock:
                            self.data_queue.put(line)
                        print(f"[LECTURA] 📥 Recibido: {line}")
                    
            except Exception as e:
                print(f"[LECTURA] ❌ Error: {e}")
                if self.is_connected:
                    # Solo marcar como desconectado si había una conexión activa
                    self.is_connected = False
                    self.data_queue.put("ERROR_CONNECTION")
                break
                
            time.sleep(0.05)  # 50ms de pausa para no saturar CPU
        
        print("[LECTURA] 🛑 Hilo de lectura terminado")

    def process_received_data(self, data):
        """Procesar datos recibidos del robot"""
        try:
            if data.startswith("DATA,"):
                # Formato: DATA,temp,volt,curr,speed_l,speed_r,tacho_l,tacho_r
                parts = data.split(',')
                if len(parts) >= 8:
                    with self.data_lock:
                        self.telemetry_data['temperatura'] = f"{self.safe_float(parts[1], 0.0):.1f}"
                        self.telemetry_data['tension'] = f"{self.safe_float(parts[2], 0.0):.2f}"
                        self.telemetry_data['corriente'] = f"{self.safe_float(parts[3], 0.0):.3f}"
                        self.telemetry_data['velocidad_izq'] = str(self.safe_int(parts[4]))
                        self.telemetry_data['velocidad_der'] = str(self.safe_int(parts[5]))
                        self.telemetry_data['tacho_izq'] = str(self.safe_int(parts[6]))
                        self.telemetry_data['tacho_der'] = str(self.safe_int(parts[7]))
                    
                    print(f"[TELEMETRÍA] ✅ Datos actualizados: T={self.telemetry_data['temperatura']}°C, "
                          f"V={self.telemetry_data['tension']}V")
                    
            elif data == "READY":
                self.log_message("🤖 Robot listo")
                
            elif data == "ROBOT_INICIADO":
                self.log_message("🚀 Robot iniciado")
                
            elif data.startswith("ERROR"):
                self.log_message(f"⚠️ {data}")
                
            else:
                self.log_message(f"📡 {data}")
                
        except Exception as e:
            print(f"[PROCESAMIENTO] ❌ Error procesando '{data}': {e}")
            self.log_message(f"❌ Error procesando datos: {e}")

    def start_ui_update_thread(self):
        """Iniciar hilo para actualizar la interfaz"""
        def update_ui():
            while True:
                try:
                    # Procesar datos de la cola
                    while not self.data_queue.empty():
                        try:
                            data = self.data_queue.get_nowait()
                            if data == "ERROR_CONNECTION":
                                # Manejar desconexión por error
                                self.root.after(0, self.handle_connection_error)
                            else:
                                self.root.after(0, lambda d=data: self.process_received_data(d))
                        except queue.Empty:
                            break
                    
                    # Actualizar telemetría en la interfaz
                    self.root.after(0, self.update_telemetry_display)
                    
                except Exception as e:
                    print(f"[UI_UPDATE] ❌ Error: {e}")
                
                time.sleep(0.1)  # 100ms de pausa
        
        ui_thread = threading.Thread(target=update_ui, daemon=True)
        ui_thread.start()

    def handle_connection_error(self):
        """Manejar error de conexión en el hilo principal"""
        if self.is_connected:
            self.is_connected = False
            self.connect_button.config(text="Conectar")
            self.connection_status.set("Estado: ❌ Conexión perdida")
            self.log_message("❌ Conexión perdida - Error de comunicación")
            
            try:
                if self.serial_port and self.serial_port.is_open:
                    self.serial_port.close()
            except:
                pass

    def update_telemetry_display(self):
        """Actualizar visualización de telemetría"""
        try:
            with self.data_lock:
                for key, label in self.telemetry_labels.items():
                    if key in self.telemetry_data:
                        label.config(text=self.telemetry_data[key])
        except Exception as e:
            print(f"[TELEMETRÍA] ❌ Error actualizando display: {e}")

    def send_command(self, command):
        """Enviar comando al robot de forma segura"""
        if not self.is_connected or not self.serial_port or not self.serial_port.is_open:
            self.log_message("❌ No conectado - No se puede enviar comando")
            return False
        
        try:
            command_bytes = f"{command}\n".encode('utf-8')
            self.serial_port.write(command_bytes)
            self.serial_port.flush()
            self.log_message(f"📤 Enviado: {command}")
            print(f"[COMANDO] 📤 Enviado: {command}")
            return True
            
        except Exception as e:
            error_msg = f"❌ Error enviando '{command}': {e}"
            self.log_message(error_msg)
            print(f"[COMANDO] {error_msg}")
            return False

    def update_motor_speeds(self, *args):
        """Actualizar velocidades de los motores"""
        left_speed = self.left_speed_var.get()
        right_speed = self.right_speed_var.get()
        
        # Actualizar etiquetas
        self.left_speed_label.config(text=str(left_speed))
        self.right_speed_label.config(text=str(right_speed))
        
        # Enviar comando al robot
        command = f"MOTOR,{left_speed},{right_speed}"
        self.send_command(command)

    def quick_move(self, left_speed, right_speed):
        """Movimiento rápido con velocidades predefinidas"""
        self.left_speed_var.set(left_speed)
        self.right_speed_var.set(right_speed)
        # update_motor_speeds se llamará automáticamente

    def emergency_stop(self):
        """Parada de emergencia"""
        self.left_speed_var.set(0)
        self.right_speed_var.set(0)
        self.send_command("STOP")
        self.log_message("🛑 PARADA DE EMERGENCIA")

    def run(self):
        """Ejecutar la aplicación"""
        try:
            print("🚀 INICIANDO INTERFAZ ROBOT CONTROL v4.0")
            print("=" * 50)
            print("📋 CONFIGURACIÓN:")
            print("   🔧 Baudrate por defecto: 38400")
            print("   📱 Puerto Bluetooth preferido: COM6")
            print("   ⚡ PWM: Pin 9 (Izq), Pin 6 (Der)")
            print("   🛡️ Watchdog: DESHABILITADO")
            print("=" * 50)
            
            self.root.mainloop()
            
        except KeyboardInterrupt:
            print("\n[SISTEMA] 🛑 Interrupción por teclado")
        except Exception as e:
            print(f"[SISTEMA] ❌ Error fatal: {e}")
            traceback.print_exc()
        finally:
            if self.is_connected:
                self.disconnect()
            print("[SISTEMA] 👋 Aplicación terminada")

if __name__ == "__main__":
    app = RobotInterface()
    app.run()