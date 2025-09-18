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
        
        # Variables de configuración PPR
        self.current_ppr = tk.IntVar(value=90)  # Valor por defecto
        self.ppr_entry_var = tk.StringVar(value="90")
        
        # Variables de calibración
        self.calibration_active = tk.BooleanVar(value=False)
        self.motor_pulses = tk.IntVar(value=0)
        self.revolutions = tk.IntVar(value=0)
        self.calculated_ppr = tk.DoubleVar(value=0.0)
        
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
                                               values=["57600", "38400", "115200", "9600"], 
                                               width=10)
        self.baud_rate_combobox.set("57600")  # Josh Newans compatible
        self.baud_rate_combobox.grid(row=0, column=3, padx=(5,10), sticky="w")
        
        # Fila 2: Botones de conexión
        self.connect_button = ttk.Button(connection_frame, text="Conectar", 
                                       command=self.toggle_connection)
        self.connect_button.grid(row=1, column=0, columnspan=2, pady=5, sticky="ew")
        
        ttk.Button(connection_frame, text="🔄 Actualizar Puertos", 
                  command=self.refresh_ports).grid(row=1, column=2, columnspan=2, 
                                                   pady=5, padx=(10,0), sticky="ew")
        
        # Fila 3: Tests específicos
        ttk.Button(connection_frame, text="🧪 Test COM12", 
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
                  command=self.increment_forward).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="⬇️ ATRÁS", 
                  command=self.increment_backward).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="⬅️ IZQUIERDA", 
                  command=self.increment_left_turn).pack(side="left", padx=5)
        ttk.Button(emergency_frame, text="➡️ DERECHA", 
                  command=self.increment_right_turn).pack(side="left", padx=5)
        
        # === FRAME DE CONFIGURACIÓN PPR ===
        ppr_frame = ttk.LabelFrame(self.root, text="⚙️ CONFIGURACIÓN ENCODER", padding="10")
        ppr_frame.pack(fill="x", padx=10, pady=5)
        
        # Mostrar PPR actual
        ttk.Label(ppr_frame, text="Pulsos por Revolución (PPR):").grid(row=0, column=0, sticky="w")
        self.current_ppr_label = ttk.Label(ppr_frame, text="90", foreground="green", font=("Arial", 10, "bold"))
        self.current_ppr_label.grid(row=0, column=1, sticky="w", padx=(5,10))
        
        # Campo de entrada para nuevo PPR
        ttk.Label(ppr_frame, text="Nuevo PPR:").grid(row=0, column=2, sticky="w", padx=(20,5))
        self.ppr_entry = ttk.Entry(ppr_frame, textvariable=self.ppr_entry_var, width=8)
        self.ppr_entry.grid(row=0, column=3, sticky="w", padx=(0,5))
        
        # Botones de configuración
        ppr_buttons_frame = ttk.Frame(ppr_frame)
        ppr_buttons_frame.grid(row=0, column=4, columnspan=2, sticky="w", padx=(10,0))
        
        ttk.Button(ppr_buttons_frame, text="📤 Aplicar", 
                  command=self.set_ppr).pack(side="left", padx=2)
        ttk.Button(ppr_buttons_frame, text="📥 Leer", 
                  command=self.get_ppr).pack(side="left", padx=2)
        ttk.Button(ppr_buttons_frame, text="🔄 Reset", 
                  command=self.reset_ppr).pack(side="left", padx=2)
        
        # Información sobre conversión
        info_frame = ttk.Frame(ppr_frame)
        info_frame.grid(row=1, column=0, columnspan=6, sticky="ew", pady=(5,0))
        
        self.ppr_info_label = ttk.Label(info_frame, text="Distancia por pulso: 6.98 mm", 
                                       foreground="blue", font=("Arial", 8))
        self.ppr_info_label.pack(anchor="w")
        
        # === FRAME DE CALIBRACIÓN OPTO ENCODER ===
        cal_frame = ttk.LabelFrame(self.root, text="🔬 CALIBRACIÓN OPTO ENCODER", padding="10")
        cal_frame.pack(fill="x", padx=10, pady=5)
        
        # Instrucciones de conexión
        instructions_frame = ttk.Frame(cal_frame)
        instructions_frame.grid(row=0, column=0, columnspan=6, sticky="ew", pady=(0,10))
        
        ttk.Label(instructions_frame, text="📌 Conexiones:", font=("Arial", 9, "bold")).pack(anchor="w")
        ttk.Label(instructions_frame, text="• Pin 4: Opto encoder (1 pulso por revolución)", 
                 foreground="darkgreen").pack(anchor="w", padx=(20,0))
        ttk.Label(instructions_frame, text="• Pin 5: Pulsos del motor driver", 
                 foreground="darkgreen").pack(anchor="w", padx=(20,0))
        
        # Controles de calibración
        controls_frame = ttk.Frame(cal_frame)
        controls_frame.grid(row=1, column=0, columnspan=6, sticky="ew")
        
        # Botones de control
        ttk.Button(controls_frame, text="▶️ Iniciar Calibración", 
                  command=self.start_calibration).pack(side="left", padx=5)
        ttk.Button(controls_frame, text="⏹️ Detener Calibración", 
                  command=self.stop_calibration).pack(side="left", padx=5)
        ttk.Button(controls_frame, text="📊 Ver Resultados", 
                  command=self.get_calibration_results).pack(side="left", padx=5)
        
        # Indicador de estado
        self.cal_status_label = ttk.Label(controls_frame, text="⚪ Desactivado", 
                                         foreground="gray")
        self.cal_status_label.pack(side="left", padx=(20,0))
        
        # Resultados de calibración
        results_frame = ttk.Frame(cal_frame)
        results_frame.grid(row=2, column=0, columnspan=6, sticky="ew", pady=(10,0))
        
        ttk.Label(results_frame, text="Pulsos del motor:").grid(row=0, column=0, sticky="w")
        self.motor_pulses_label = ttk.Label(results_frame, text="0", foreground="blue", font=("Arial", 10, "bold"))
        self.motor_pulses_label.grid(row=0, column=1, sticky="w", padx=(5,20))
        
        ttk.Label(results_frame, text="Revoluciones:").grid(row=0, column=2, sticky="w")
        self.revolutions_label = ttk.Label(results_frame, text="0", foreground="blue", font=("Arial", 10, "bold"))
        self.revolutions_label.grid(row=0, column=3, sticky="w", padx=(5,20))
        
        ttk.Label(results_frame, text="PPR Calculado:").grid(row=1, column=0, sticky="w")
        self.calculated_ppr_label = ttk.Label(results_frame, text="0.00", foreground="red", font=("Arial", 10, "bold"))
        self.calculated_ppr_label.grid(row=1, column=1, sticky="w", padx=(5,20))
        
        # Botón para aplicar PPR calculado
        ttk.Button(results_frame, text="✅ Aplicar PPR Calculado", 
                  command=self.apply_calculated_ppr).grid(row=1, column=2, columnspan=2, sticky="w", padx=(20,0))
        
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
            # Auto-seleccionar COM12 si está disponible, sino el primero
            if 'COM12' in sorted_ports:
                self.port_combobox.set('COM12')
                print("✅ AUTO-SELECCIONADO: COM12 (Arduino preferido)")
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
                    # Enviar PING Josh Newans
                    self.serial_port.write(b"p\r")  # Josh Newans ping command
                    self.serial_port.flush()
                    time.sleep(0.2)
                    
                    # Leer respuesta con timeout estricto
                    response_timeout = time.time() + 1.5
                    while time.time() < response_timeout:
                        if self.serial_port.in_waiting > 0:
                            try:
                                response = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                                print(f"[CONEXIÓN] Respuesta: '{response}'")
                                
                                if response == "PONG" or response == "JOSH_NEWANS_MOTOR_CONTROL_READY":
                                    print("[CONEXIÓN] ✅ Josh Newans detectado!")
                                    success = True
                                    break
                                elif response == "READY":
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
        """Test específico para COM12 con diagnóstico detallado"""
        port = "COM12"
        baud_rate = "57600"
        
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
                    test_serial.write(b"p\r")  # Josh Newans ping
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
                                
                                if (response == "PONG" or response == "READY" or 
                                    response.startswith("DATA,") or response == "ROBOT_INICIADO" or
                                    response == "JOSH_NEWANS_MOTOR_CONTROL_READY"):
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
            # Filtrar mensajes AUTO_STOP_TRIGGERED para reducir ruido
            if data == "AUTO_STOP_TRIGGERED":
                # Solo mostrar cada 10 mensajes AUTO_STOP para reducir spam
                if not hasattr(self, '_auto_stop_counter'):
                    self._auto_stop_counter = 0
                self._auto_stop_counter += 1
                
                if self._auto_stop_counter % 10 == 0:
                    self.log_message(f"🛡️ Auto-stop activo (#{self._auto_stop_counter})")
                return
            
            # Procesar telemetría Josh Newans: DATA,leftPWM,rightPWM,timestamp,status
            if data.startswith("DATA,"):
                parts = data.split(',')
                if len(parts) >= 5:  # Josh Newans format: DATA,leftPWM,rightPWM,timestamp,status
                    with self.data_lock:
                        # Josh Newans telemetry format
                        left_pwm = self.safe_int(parts[1])
                        right_pwm = self.safe_int(parts[2])
                        timestamp = self.safe_int(parts[3])
                        status = parts[4] if len(parts) > 4 else "UNKNOWN"
                        
                        # Actualizar telemetría con formato Josh Newans
                        self.telemetry_data['velocidad_izq'] = str(left_pwm)
                        self.telemetry_data['velocidad_der'] = str(right_pwm)
                        self.telemetry_data['temperatura'] = "N/A"  # Josh Newans no envía temperatura
                        self.telemetry_data['tension'] = "N/A"     # Josh Newans no envía tensión
                        self.telemetry_data['corriente'] = "N/A"   # Josh Newans no envía corriente
                        self.telemetry_data['tacho_izq'] = str(timestamp)  # Usar timestamp como referencia
                        self.telemetry_data['tacho_der'] = status
                    
                    print(f"[DEBUG] PWM LH: {left_pwm}, RH: {right_pwm}")
                    # Solo mostrar cada 5 telemetrías para reducir spam
                    if not hasattr(self, '_telemetry_counter'):
                        self._telemetry_counter = 0
                    self._telemetry_counter += 1
                    
                    if self._telemetry_counter % 5 == 0:
                        self.log_message(f"📊 PWM: L={left_pwm}, R={right_pwm}, Status={status}")
                    
                elif len(parts) >= 8:  # Formato anterior: DATA,temp,volt,curr,speed_l,speed_r,tacho_l,tacho_r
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
                    
            elif data == "READY" or data == "JOSH_NEWANS_MOTOR_CONTROL_READY":
                self.log_message("🤖 Robot listo (Josh Newans)")
                
            elif data == "ROBOT_INICIADO":
                self.log_message("🚀 Robot iniciado")
                
            elif data == "PONG":
                self.log_message("🏓 Ping exitoso")
                
            elif data.startswith("PWM_SET:"):
                self.log_message(f"⚡ {data}")
                
            elif data.startswith("MOTORS_"):
                self.log_message(f"🔧 {data}")
                
            elif data.startswith("ERROR") or data.startswith("UNKNOWN_COMMAND"):
                self.log_message(f"⚠️ {data}")
                
            elif data.startswith("BAUDRATE:") or data.startswith("Commands:"):
                self.log_message(f"ℹ️ {data}")
                
            elif data.startswith("PPR_SET:"):
                # Procesar respuesta de configuración PPR: PPR_SET: 90 pulses/rev, 6.981 mm/pulse
                self.log_message(f"⚙️ {data}")
                # Extraer valor PPR de la respuesta
                if "pulses/rev" in data:
                    try:
                        ppr_part = data.split(":")[1].strip().split()[0]
                        ppr_value = int(ppr_part)
                        self.root.after(10, lambda: self.update_ppr_display(ppr_value))
                    except (ValueError, IndexError):
                        pass
                        
            elif data.startswith("PPR_CURRENT:"):
                # Procesar respuesta de lectura PPR: PPR_CURRENT: 90 pulses/rev, 6.981 mm/pulse
                self.log_message(f"📥 {data}")
                # Extraer valor PPR de la respuesta
                if "pulses/rev" in data:
                    try:
                        ppr_part = data.split(":")[1].strip().split()[0]
                        ppr_value = int(ppr_part)
                        self.root.after(10, lambda: self.update_ppr_display(ppr_value))
                    except (ValueError, IndexError):
                        pass
                        
            elif data.startswith("PPR_ERROR:"):
                # Procesar errores PPR
                self.log_message(f"❌ {data}")
                
            elif data.startswith("Robot Config:"):
                # Procesar información inicial del robot incluyendo PPR
                self.log_message(f"🤖 {data}")
                # Extraer PPR del mensaje inicial: "Robot Config: Wheel=20cm, Wheelbase=70cm, Encoder=90ppr"
                if "Encoder=" in data and "ppr" in data:
                    try:
                        encoder_part = data.split("Encoder=")[1].split("ppr")[0]
                        ppr_value = int(encoder_part)
                        self.root.after(10, lambda: self.update_ppr_display(ppr_value))
                    except (ValueError, IndexError):
                        pass
                        
            elif data.startswith("CALIBRATION_STARTED:"):
                # Calibración iniciada
                self.log_message(f"🔬 {data}")
                self.calibration_active.set(True)
                self.cal_status_label.config(text="🟢 Activo", foreground="green")
                
            elif data.startswith("CALIBRATION_STOPPED"):
                # Calibración detenida
                self.log_message(f"🔬 {data}")
                self.calibration_active.set(False)
                self.cal_status_label.config(text="🔴 Detenido", foreground="red")
                
            elif data.startswith("REVOLUTION_DETECTED:"):
                # Revolución detectada por opto encoder
                try:
                    rev_count = int(data.split(":")[1].strip())
                    self.revolutions.set(rev_count)
                    self.root.after(10, self.update_calibration_display)
                    self.log_message(f"🔄 Revolución #{rev_count} detectada")
                except (ValueError, IndexError):
                    self.log_message(f"🔬 {data}")
                    
            elif data.startswith("MOTOR_PULSE_COUNT:"):
                # Conteo de pulsos del motor
                try:
                    pulse_count = int(data.split(":")[1].strip())
                    self.motor_pulses.set(pulse_count)
                    self.root.after(10, self.update_calibration_display)
                except (ValueError, IndexError):
                    self.log_message(f"🔬 {data}")
                    
            elif data.startswith("CALIBRATION_RESULT:"):
                # Resultado de calibración con PPR calculado
                self.log_message(f"📊 {data}")
                # Extraer PPR calculado: "CALIBRATION_RESULT: 87.50 PPR (350 pulses / 4 revolutions)"
                if "PPR" in data:
                    try:
                        ppr_part = data.split(":")[1].strip().split()[0]
                        calculated_ppr = float(ppr_part)
                        self.calculated_ppr.set(calculated_ppr)
                        self.root.after(10, self.update_calibration_display)
                    except (ValueError, IndexError):
                        pass
                        
            elif data.startswith("CALIBRATION_SUMMARY:"):
                # Resumen de calibración
                self.log_message(f"📋 {data}")
                # Extraer valores: "CALIBRATION_SUMMARY: 350 motor pulses, 4 revolutions in 5000 ms"
                try:
                    parts = data.split(":")
                    if len(parts) > 1:
                        summary = parts[1].strip()
                        if "motor pulses" in summary and "revolutions" in summary:
                            pulses_part = summary.split("motor pulses")[0].strip()
                            revs_part = summary.split("motor pulses,")[1].split("revolutions")[0].strip()
                            self.motor_pulses.set(int(pulses_part))
                            self.revolutions.set(int(revs_part))
                            self.root.after(10, self.update_calibration_display)
                except (ValueError, IndexError):
                    pass
                    
            elif data.startswith("CALCULATED_PPR:"):
                # PPR calculado final
                self.log_message(f"🧮 {data}")
                try:
                    ppr_value = float(data.split(":")[1].strip().split()[0])
                    self.calculated_ppr.set(ppr_value)
                    self.root.after(10, self.update_calibration_display)
                except (ValueError, IndexError):
                    pass
                    
            elif data.startswith("Calibration:"):
                # Información de calibración
                self.log_message(f"ℹ️ {data}")
                
            else:
                # Solo mostrar otros mensajes ocasionalmente para evitar spam
                if len(data) > 0 and not data.isspace():
                    if not hasattr(self, '_other_msg_counter'):
                        self._other_msg_counter = 0
                    self._other_msg_counter += 1
                    
                    if self._other_msg_counter % 20 == 0 or len(data) < 50:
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
        
        # Enviar comando Josh Newans: o <LEFT_PWM> <RIGHT_PWM>
        command = f"o {left_speed} {right_speed}"
        self.send_command(command)

    def quick_move(self, left_speed, right_speed):
        """Movimiento rápido con velocidades predefinidas"""
        self.left_speed_var.set(left_speed)
        self.right_speed_var.set(right_speed)
        # update_motor_speeds se llamará automáticamente

    def increment_forward(self):
        """Incrementar velocidad hacia adelante en 1 PWM"""
        current_left = self.left_speed_var.get()
        current_right = self.right_speed_var.get()
        # Incrementar ambos motores en +1 (máximo 255)
        new_left = min(255, current_left + 1)
        new_right = min(255, current_right + 1)
        self.left_speed_var.set(new_left)
        self.right_speed_var.set(new_right)

    def increment_backward(self):
        """Incrementar velocidad hacia atrás en 1 PWM"""
        current_left = self.left_speed_var.get()
        current_right = self.right_speed_var.get()
        # Decrementar ambos motores en -1 (mínimo -255)
        new_left = max(-255, current_left - 1)
        new_right = max(-255, current_right - 1)
        self.left_speed_var.set(new_left)
        self.right_speed_var.set(new_right)

    def increment_left_turn(self):
        """Incrementar giro a la izquierda en 1 PWM"""
        current_left = self.left_speed_var.get()
        current_right = self.right_speed_var.get()
        # Izquierda: motor izquierdo hacia atrás, derecho hacia adelante
        new_left = max(-255, current_left - 1)
        new_right = min(255, current_right + 1)
        self.left_speed_var.set(new_left)
        self.right_speed_var.set(new_right)

    def increment_right_turn(self):
        """Incrementar giro a la derecha en 1 PWM"""
        current_left = self.left_speed_var.get()
        current_right = self.right_speed_var.get()
        # Derecha: motor izquierdo hacia adelante, derecho hacia atrás
        new_left = min(255, current_left + 1)
        new_right = max(-255, current_right - 1)
        self.left_speed_var.set(new_left)
        self.right_speed_var.set(new_right)

    def emergency_stop(self):
        """Parada de emergencia"""
        self.left_speed_var.set(0)
        self.right_speed_var.set(0)
        # Enviar comando Josh Newans para parar
        self.send_command("r")  # Reset/stop command
        self.log_message("🛑 PARADA DE EMERGENCIA (Josh Newans)")

    def start_calibration(self):
        """Iniciar calibración de opto encoder"""
        try:
            self.send_command("C")  # Start calibration command
            self.calibration_active.set(True)
            self.cal_status_label.config(text="🟢 Activo", foreground="green")
            self.motor_pulses.set(0)
            self.revolutions.set(0)
            self.calculated_ppr.set(0.0)
            self.update_calibration_display()
            self.log_message("🔬 Calibración iniciada - Haz girar el motor a velocidad constante")
        except Exception as e:
            self.log_message(f"❌ Error iniciando calibración: {e}")

    def stop_calibration(self):
        """Detener calibración de opto encoder"""
        try:
            self.send_command("S")  # Stop calibration command  
            self.calibration_active.set(False)
            self.cal_status_label.config(text="🔴 Detenido", foreground="red")
            self.log_message("🔬 Calibración detenida")
        except Exception as e:
            self.log_message(f"❌ Error deteniendo calibración: {e}")

    def get_calibration_results(self):
        """Obtener resultados de calibración"""
        try:
            self.send_command("R")  # Get calibration results
            self.log_message("📊 Solicitando resultados de calibración...")
        except Exception as e:
            self.log_message(f"❌ Error obteniendo resultados: {e}")

    def apply_calculated_ppr(self):
        """Aplicar el PPR calculado por calibración"""
        try:
            calculated_value = self.calculated_ppr.get()
            if calculated_value > 0:
                # Redondear a entero más cercano
                ppr_value = int(round(calculated_value))
                self.ppr_entry_var.set(str(ppr_value))
                self.set_ppr()
                self.log_message(f"✅ PPR calculado aplicado: {ppr_value}")
            else:
                self.log_message("❌ No hay valor PPR calculado válido")
        except Exception as e:
            self.log_message(f"❌ Error aplicando PPR calculado: {e}")

    def update_calibration_display(self):
        """Actualizar la visualización de calibración"""
        try:
            self.motor_pulses_label.config(text=str(self.motor_pulses.get()))
            self.revolutions_label.config(text=str(self.revolutions.get()))
            self.calculated_ppr_label.config(text=f"{self.calculated_ppr.get():.2f}")
        except Exception as e:
            self.log_message(f"❌ Error actualizando display calibración: {e}")

    def set_ppr(self):
        """Configurar nuevos pulsos por revolución"""
        try:
            new_ppr = int(self.ppr_entry_var.get())
            if new_ppr < 1 or new_ppr > 10000:
                self.log_message(f"❌ PPR fuera de rango (1-10000): {new_ppr}")
                return
                
            # Enviar comando PPR al Arduino
            command = f"P {new_ppr}"
            self.send_command(command)
            self.log_message(f"📤 Configurando PPR: {new_ppr}")
            
            # Actualizar valor local después de un breve delay
            self.root.after(100, self.get_ppr)
            
        except ValueError:
            self.log_message("❌ PPR debe ser un número entero")
        except Exception as e:
            self.log_message(f"❌ Error configurando PPR: {e}")

    def get_ppr(self):
        """Leer valor actual de PPR del Arduino"""
        try:
            command = "G"
            self.send_command(command)
            self.log_message("📥 Solicitando PPR actual...")
        except Exception as e:
            self.log_message(f"❌ Error leyendo PPR: {e}")

    def reset_ppr(self):
        """Resetear PPR al valor por defecto (90)"""
        try:
            self.ppr_entry_var.set("90")
            self.set_ppr()
            self.log_message("🔄 PPR reseteado a 90")
        except Exception as e:
            self.log_message(f"❌ Error reseteando PPR: {e}")

    def update_ppr_display(self, ppr_value):
        """Actualizar la interfaz con el valor PPR actual"""
        try:
            ppr = int(ppr_value)
            self.current_ppr.set(ppr)
            self.current_ppr_label.config(text=str(ppr))
            
            # Calcular distancia por pulso (asumiendo rueda de 20cm)
            wheel_circumference = 0.20 * 3.14159  # 20cm * π
            distance_per_pulse = wheel_circumference / ppr * 1000  # en mm
            
            self.ppr_info_label.config(text=f"Distancia por pulso: {distance_per_pulse:.2f} mm")
            self.log_message(f"✅ PPR actualizado: {ppr} ({distance_per_pulse:.2f} mm/pulso)")
            
        except ValueError:
            self.log_message(f"❌ Valor PPR inválido: {ppr_value}")
        except Exception as e:
            self.log_message(f"❌ Error actualizando PPR: {e}")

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