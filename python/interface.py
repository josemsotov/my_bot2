import tkinter as tk
from tkinter import ttk, font
import serial
import serial.tools.list_ports
import threading
import time
import math
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import numpy as np
from collections import deque

class MotorControlGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Control de Robot Diferencial - Bluetooth")
        self.root.geometry("1800x1300")  # Ventana más grande para gráficos de 50%+ de pantalla
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # --- Variables de Estado ---
        self.serial_port = None
        self.is_connected = False
        self.reading_thread = None
        self.operation_mode = tk.StringVar(value="Offline")
        self.wheel_diameter_cm = 22.0
        
        # --- Variable para controlar PWM de avance ---
        self.forward_pwm = 0  # PWM inicial SEGURO - empieza en 0

        # --- Datos para gráficos de telemetría ---
        self.max_data_points = 100  # Número máximo de puntos en el gráfico
        self.time_data = deque(maxlen=self.max_data_points)
        self.pwm_lh_data = deque(maxlen=self.max_data_points)
        self.pwm_rh_data = deque(maxlen=self.max_data_points)
        self.speed_lh_data = deque(maxlen=self.max_data_points)
        self.speed_rh_data = deque(maxlen=self.max_data_points)
        self.start_time = time.time()

        # --- Variables para control por teclado ---
        self.keyboard_control_enabled = tk.BooleanVar(value=True)
        self.keys_pressed = set()  # Conjunto de teclas actualmente presionadas
        self.keyboard_speed = 100  # Velocidad base para control por teclado
        self.is_moving = False  # Flag para evitar comandos duplicados
        
        # Variables para emular comportamiento de botones virtuales
        self.keyboard_repeat_timer = None  # Timer para repetición de teclas
        self.current_direction = None  # Dirección actual del movimiento
        self.is_reversing = False  # Flag para indicar si está en modo reversa

        # --- Variables para modo oscuro ---
        self.dark_mode = tk.BooleanVar(value=False)

        # --- Variables de Telemetría y Estado ---
        self.telemetry_vars = {
            'rpm_lh': tk.StringVar(value="N/A"), 'rpm_rh': tk.StringVar(value="N/A"),
            'pulses_lh': tk.StringVar(value="N/A"), 'pulses_rh': tk.StringVar(value="N/A"),
            'speed_lh': tk.StringVar(value="N/A"), 'speed_rh': tk.StringVar(value="N/A")
        }
        self.pin_states = {
            'pwm_lh': tk.StringVar(value="0"), 'dir_lh': tk.StringVar(value="LOW"),
            'stop_lh': tk.StringVar(value="HIGH"), 'brake_lh': tk.StringVar(value="LOW"),
            'pwm_rh': tk.StringVar(value="0"), 'dir_rh': tk.StringVar(value="LOW"),
            'stop_rh': tk.StringVar(value="HIGH"), 'brake_rh': tk.StringVar(value="LOW")
        }
        self.invert_dir_lh = tk.BooleanVar()
        self.invert_dir_rh = tk.BooleanVar()

        # --- Estilos ---
        self.style = ttk.Style()
        self.setup_styles()

        # --- Layout Principal ---
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill="both", expand=True)

        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill="x", pady=(0, 10))
        self.create_connection_widgets(top_frame)
        self.create_mode_widgets(top_frame)
        top_frame.columnconfigure(0, weight=3)
        top_frame.columnconfigure(1, weight=1)

        mid_frame = ttk.Frame(main_frame)
        mid_frame.pack(fill="both", expand=True)
        self.create_control_widgets(mid_frame)
        self.create_telemetry_widgets(mid_frame)
        mid_frame.columnconfigure(0, weight=1)
        mid_frame.columnconfigure(1, weight=2)

        # Solo crear los gráficos en el main_frame, la tabla de pines va dentro de telemetría
        self.create_telemetry_graphs(main_frame)
        self.update_ui_for_mode()
        self.refresh_ports()
        
        # --- Configurar control por teclado ---
        self.setup_keyboard_control()

    def create_connection_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Conexión Bluetooth", padding="10")
        frame.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        frame.columnconfigure(0, weight=2)
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(2, weight=1)
        frame.columnconfigure(3, weight=1)

        ttk.Label(frame, text="Puerto COM:").grid(row=0, column=0, sticky="w", padx=(0,5))
        self.port_combobox = ttk.Combobox(frame, state="readonly")
        self.port_combobox.grid(row=1, column=0, sticky="ew", padx=(0, 5))

        ttk.Label(frame, text="Velocidad:").grid(row=0, column=1, sticky="w", padx=5)
        self.baud_rate_combobox = ttk.Combobox(frame, values=['9600', '38400', '57600', '115200'], state="readonly")
        self.baud_rate_combobox.set('9600')
        self.baud_rate_combobox.grid(row=1, column=1, sticky="ew", padx=5)

        self.refresh_button = ttk.Button(frame, text="Refrescar", command=self.refresh_ports)
        self.refresh_button.grid(row=1, column=2, sticky="ew", padx=5)

        self.connect_button = ttk.Button(frame, text="Conectar", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=3, sticky="ew")
        
        self.force_connect_button = ttk.Button(frame, text="Conectar Directo", command=self.force_connection)
        self.force_connect_button.grid(row=2, column=3, sticky="ew", pady=(2, 0))

        self.connection_status = tk.StringVar(value="Estado: Desconectado")
        ttk.Label(frame, textvariable=self.connection_status, anchor="center").grid(row=3, column=0, columnspan=4, sticky="ew", pady=(5,0))

    def create_mode_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Modo", padding="10")
        frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # Modo de operación
        ttk.Radiobutton(frame, text="Offline", variable=self.operation_mode, value="Offline", command=self.update_ui_for_mode).pack(side="left", expand=True)
        ttk.Radiobutton(frame, text="Online", variable=self.operation_mode, value="Online", command=self.update_ui_for_mode).pack(side="left", expand=True)
        
        # Separador
        ttk.Separator(frame, orient='vertical').pack(side="left", fill="y", padx=10)
        
        # Modo oscuro
        ttk.Checkbutton(frame, text="🌙 Modo Oscuro", variable=self.dark_mode, command=self.toggle_dark_mode).pack(side="left", padx=(5, 0))

    def create_control_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Controles del Robot", padding="10")
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        
        # Controles de avance con PWM variable
        forward_frame = ttk.Frame(frame)
        forward_frame.pack(fill="x", pady=2)
        ttk.Button(forward_frame, text="▲+\nAvanzar+", command=lambda: self.send_robot_command("FORWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(forward_frame, text="▲-\nAvanzar-", command=lambda: self.send_robot_command("FORWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar PWM actual de avance
        self.forward_pwm_label = ttk.Label(frame, text=f"PWM Avance: {self.forward_pwm}")
        self.forward_pwm_label.pack(fill="x", pady=2)
        
        turn_frame = ttk.Frame(frame)
        turn_frame.pack(fill="x", pady=2)
        ttk.Button(turn_frame, text="◄ Girar LH", command=lambda: self.send_robot_command("LEFT")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(turn_frame, text="Girar RH ►", command=lambda: self.send_robot_command("RIGHT")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        ttk.Button(frame, text="▼\nRetroceder", command=lambda: self.send_robot_command("BACKWARD")).pack(fill="x", pady=2)
        ttk.Button(frame, text="■\nPARADA", command=lambda: self.send_robot_command("STOP"), style="Stop.TButton").pack(fill="x", pady=(10, 2))
        
        settings_frame = ttk.LabelFrame(frame, text="Ajustes", padding="10")
        settings_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Label(settings_frame, text="Velocidad Giro/Reversa:").pack(fill="x")
        self.turn_speed_slider = ttk.Scale(settings_frame, from_=50, to=200, orient="horizontal")
        self.turn_speed_slider.set(100)
        self.turn_speed_slider.pack(fill="x", pady=(0, 10))
        
        ttk.Checkbutton(settings_frame, text="Invertir Dir. LH", variable=self.invert_dir_lh, command=lambda: self.send_inversion_command('L')).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Invertir Dir. RH", variable=self.invert_dir_rh, command=lambda: self.send_inversion_command('R')).pack(anchor="w")
        
        # --- Control por teclado ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control por Teclado:", font=font.Font(weight="bold")).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Habilitar control por teclado", variable=self.keyboard_control_enabled).pack(anchor="w")
        
        # Etiquetas de ayuda para las teclas
        help_text = "↑: Avanzar+ | ↓: Avanzar-/Retroceder | ←→: Girar | Espacio: Parar"
        ttk.Label(settings_frame, text=help_text, font=("Segoe UI", 8), foreground="gray").pack(anchor="w", pady=(2, 0))
        
        # Estado del control por teclado
        self.keyboard_status_label = ttk.Label(settings_frame, text=f"PWM: {self.forward_pwm}", font=("Segoe UI", 8))
        self.keyboard_status_label.pack(anchor="w", pady=(2, 0))

    def create_telemetry_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Telemetría y Estados", padding="10")
        frame.grid(row=0, column=1, sticky="nsew")
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=1)
        
        # Sección de telemetría
        ttk.Label(frame, text="Motor Izquierdo (LH)", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0,5))
        ttk.Label(frame, text="Motor Derecho (RH)", style="Header.TLabel").grid(row=0, column=2, columnspan=2, pady=(0,5))
        
        labels = ["PWM Actual:", "Pulsos:", "Velocidad (m/s):"]
        vars_lh = [self.pin_states['pwm_lh'], self.telemetry_vars['pulses_lh'], self.telemetry_vars['speed_lh']]
        vars_rh = [self.pin_states['pwm_rh'], self.telemetry_vars['pulses_rh'], self.telemetry_vars['speed_rh']]
        
        for i, label in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=i+1, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=vars_lh[i]).grid(row=i+1, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=i+1, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=vars_rh[i]).grid(row=i+1, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=4, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de estados de pines integrada
        ttk.Label(frame, text="Estado Lógico de Pines (Comandos)", style="Header.TLabel").grid(row=5, column=0, columnspan=4, pady=(5,5))
        
        headers = ["Pin", "Motor LH", "Motor RH"]
        for i, header in enumerate(headers):
            ttk.Label(frame, text=header, font=font.Font(weight="bold")).grid(row=6, column=i, padx=5, pady=2)
        
        pins = ["PWM", "DIR", "STOP", "BRAKE"]
        for i, pin in enumerate(pins):
            ttk.Label(frame, text=pin).grid(row=i+7, column=0, padx=5, pady=2, sticky="w")
        
        for i, pin in enumerate(['pwm_lh', 'dir_lh', 'stop_lh', 'brake_lh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=i+7, column=1, padx=5, pady=2)
        
        for i, pin in enumerate(['pwm_rh', 'dir_rh', 'stop_rh', 'brake_rh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=i+7, column=2, padx=5, pady=2)

    def update_pin_status_table(self, command, speed=0):
        # NO resetear PWM actual ya que viene desde la telemetría real del Arduino
        # Solo resetear otros estados
        self.pin_states['stop_lh'].set("HIGH"); self.pin_states['stop_rh'].set("HIGH")
        self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
        
        dir_lh_logic = "LOW" if not self.invert_dir_lh.get() else "HIGH"
        dir_rh_logic = "HIGH" if not self.invert_dir_rh.get() else "LOW"
        
        if command in ["FORWARD", "FORWARD+", "FORWARD-"]:
            # Los valores PWM se actualizan desde telemetría real, no desde aquí
            self.pin_states['dir_lh'].set(dir_lh_logic); self.pin_states['dir_rh'].set(dir_rh_logic)
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "BACKWARD":
            # Los valores PWM se actualizan desde telemetría real del Arduino
            self.pin_states['dir_lh'].set("HIGH" if not self.invert_dir_lh.get() else "LOW")
            self.pin_states['dir_rh'].set("LOW" if not self.invert_dir_rh.get() else "HIGH")
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "LEFT":
            # Los valores PWM se actualizan desde telemetría real del Arduino
            self.pin_states['dir_lh'].set("HIGH" if not self.invert_dir_lh.get() else "LOW")
            self.pin_states['dir_rh'].set(dir_rh_logic)
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "RIGHT":
            # Los valores PWM se actualizan desde telemetría real del Arduino
            self.pin_states['dir_lh'].set(dir_lh_logic)
            self.pin_states['dir_rh'].set("LOW" if not self.invert_dir_rh.get() else "HIGH")
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "STOP":
            # Cuando se detiene, los PWM deberían ir a 0 desde Arduino, no desde aquí
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
            self.pin_states['brake_lh'].set("HIGH"); self.pin_states['brake_rh'].set("HIGH")

    def create_telemetry_graphs(self, parent):
        """Crear gráficos de telemetría en tiempo real"""
        frame = ttk.LabelFrame(parent, text="Gráficos de Telemetría en Tiempo Real", padding="10")
        frame.pack(fill="both", expand=True, pady=(10, 0))
        
        # Configurar matplotlib para usar un estilo limpio
        plt.style.use('default')
        
        # Crear figura con subplots - DEBE ocupar mínimo 50% de pantalla
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(22, 20))
        self.fig.suptitle('Telemetría del Robot en Tiempo Real', fontsize=16, fontweight='bold')
        
        # Configurar primer subplot - PWM
        self.ax1.set_title('PWM de Motores', fontweight='bold', fontsize=14)
        self.ax1.set_ylabel('PWM (0-255)', fontsize=12)
        self.ax1.grid(True, alpha=0.3)
        self.ax1.set_ylim(0, 255)
        
        # Configurar segundo subplot - Velocidad
        self.ax2.set_title('Velocidad de Motores', fontweight='bold', fontsize=14)
        self.ax2.set_ylabel('Velocidad (m/s)', fontsize=12)
        self.ax2.set_xlabel('Tiempo (s)', fontsize=12)
        self.ax2.grid(True, alpha=0.3)
        self.ax2.set_ylim(0, 5.0)  # Ajustar según velocidad máxima esperada
        
        # Inicializar líneas de los gráficos - Líneas bien proporcionadas
        self.line_pwm_lh, = self.ax1.plot([], [], 'b-', linewidth=3, label='Motor LH')
        self.line_pwm_rh, = self.ax1.plot([], [], 'r-', linewidth=3, label='Motor RH')
        self.line_speed_lh, = self.ax2.plot([], [], 'b-', linewidth=3, label='Motor LH')
        self.line_speed_rh, = self.ax2.plot([], [], 'r-', linewidth=3, label='Motor RH')
        
        # Agregar leyendas con tamaño apropiado
        self.ax1.legend(loc='upper right', fontsize=11)
        self.ax2.legend(loc='upper right', fontsize=11)
        
        # Ajustar espaciado optimizado para mitad de pantalla
        self.fig.tight_layout(pad=2.5)
        
        # Integrar matplotlib con tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        
        # Aplicar tema inicial a los gráficos
        self.update_graph_theme()
        
        # Iniciar animación de gráficos - Con configuración para evitar warnings
        self.animation = FuncAnimation(self.fig, self.update_graphs, interval=100, blit=False, cache_frame_data=False)

    def update_graphs(self, frame_num):
        """Actualizar gráficos con nuevos datos"""
        if not self.is_connected:
            return
        
        # Agregar punto de tiempo actual
        current_time = time.time() - self.start_time
        self.time_data.append(current_time)
        
        # Obtener valores actuales de PWM y velocidad
        try:
            pwm_lh = int(self.pin_states['pwm_lh'].get())
            pwm_rh = int(self.pin_states['pwm_rh'].get())
            speed_lh = float(self.telemetry_vars['speed_lh'].get()) if self.telemetry_vars['speed_lh'].get() != "N/A" else 0.0
            speed_rh = float(self.telemetry_vars['speed_rh'].get()) if self.telemetry_vars['speed_rh'].get() != "N/A" else 0.0
        except ValueError:
            pwm_lh = pwm_rh = 0
            speed_lh = speed_rh = 0.0
        
        # Agregar datos a las colas
        self.pwm_lh_data.append(pwm_lh)
        self.pwm_rh_data.append(pwm_rh)
        self.speed_lh_data.append(speed_lh)
        self.speed_rh_data.append(speed_rh)
        
        # Actualizar gráficos solo si hay datos
        if len(self.time_data) > 1:
            # Actualizar líneas PWM
            self.line_pwm_lh.set_data(list(self.time_data), list(self.pwm_lh_data))
            self.line_pwm_rh.set_data(list(self.time_data), list(self.pwm_rh_data))
            
            # Actualizar líneas de velocidad
            self.line_speed_lh.set_data(list(self.time_data), list(self.speed_lh_data))
            self.line_speed_rh.set_data(list(self.time_data), list(self.speed_rh_data))
            
            # Ajustar límites de tiempo para mostrar ventana deslizante de 30 segundos
            if current_time > 30:
                self.ax1.set_xlim(current_time - 30, current_time)
                self.ax2.set_xlim(current_time - 30, current_time)
            else:
                self.ax1.set_xlim(0, max(30, current_time))
                self.ax2.set_xlim(0, max(30, current_time))
            
            # Ajustar límites Y dinámicamente para velocidad
            if max(self.speed_lh_data + self.speed_rh_data) > 0:
                max_speed = max(self.speed_lh_data + self.speed_rh_data) * 1.1
                self.ax2.set_ylim(0, max(5.0, max_speed))

    def refresh_ports(self):
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combobox['values'] = ports
        if ports:
            # Set COM6 as default if available, since we know it works
            if "COM6" in ports:
                self.port_combobox.set("COM6")
            else:
                self.port_combobox.set(ports[0])

    def toggle_connection(self):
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

            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3)
            
            # Test connection with multiple PING attempts
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            
            success = False
            for attempt in range(3):
                self.serial_port.write(b"PING\n")
                time.sleep(0.2)  # Give Arduino time to process
                
                # Read multiple lines to find READY response
                for _ in range(5):  # Try reading up to 5 lines
                    if self.serial_port.in_waiting > 0:
                        response = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                        
                        if response == "READY":
                            success = True
                            break
                        elif response.startswith("DATA,"):
                            # Arduino is sending telemetry, so it's working
                            # Let's try to establish clean communication
                            continue
                    time.sleep(0.1)
                
                if success:
                    break
                
                # Clear any remaining data
                self.serial_port.flushInput()
                time.sleep(0.5)

            if success:
                self.is_connected = True
                self.connect_button.config(text="Desconectar")
                self.connection_status.set(f"Estado: Conectado a {port}")
                self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                self.reading_thread.start()
            else:
                self.connection_status.set(f"Estado: Sin respuesta READY válida de {port}")
                self.serial_port.close()

        except serial.SerialException as e:
            error_msg = str(e)
            if "Access is denied" in error_msg:
                error_msg = f"Acceso denegado a {port}. ¿Otro programa lo usa?"
            
            self.connection_status.set(f"Estado: {error_msg}")
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

    def force_connection(self):
        """Conectar directamente sin verificar PING (útil si Arduino ya está enviando datos)"""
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

            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3)
            
            # Conexión directa sin PING
            self.is_connected = True
            self.connect_button.config(text="Desconectar")
            self.force_connect_button.config(text="Desconectar")
            self.connection_status.set(f"Estado: Conectado directamente a {port}")
            self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.reading_thread.start()

        except serial.SerialException as e:
            error_msg = str(e)
            if "Access is denied" in error_msg:
                error_msg = f"Acceso denegado a {port}. ¿Otro programa lo usa?"
            
            self.connection_status.set(f"Estado: {error_msg}")
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

    def disconnect(self):
        self.is_connected = False
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        self.connect_button.config(text="Conectar")
        self.force_connect_button.config(text="Conectar Directo")
        self.connection_status.set("Estado: Desconectado")
        self.update_ui_for_mode()

    def send_robot_command(self, command):
        speed = int(self.turn_speed_slider.get())
        
        # Manejar comandos de PWM variable para avanzar de forma SEGURA
        if command == "FORWARD+":
            # Incremento seguro de 10 PWM por vez
            self.forward_pwm = min(255, self.forward_pwm + 10)  
            self.forward_pwm_label.config(text=f"PWM Avance: {self.forward_pwm}")
            command = "FORWARD"  # Enviar FORWARD al Arduino
        elif command == "FORWARD-":
            # Decremento seguro de 10 PWM por vez (mínimo 0 para permitir parada completa)
            self.forward_pwm = max(0, self.forward_pwm - 10)  
            self.forward_pwm_label.config(text=f"PWM Avance: {self.forward_pwm}")
            command = "FORWARD"  # Enviar FORWARD al Arduino
        
        if self.operation_mode.get() == "Online" and self.is_connected:
            # Solo actualizar tabla de estados en modo Online
            self.update_pin_status_table(command, speed)
            
            try:
                if command in ["LEFT", "RIGHT", "BACKWARD"]:
                    full_command = f"{command},{speed}\n"
                elif command == "FORWARD":
                    # Enviar FORWARD con PWM específico
                    full_command = f"{command},{self.forward_pwm}\n"
                else:
                    full_command = f"{command}\n"
                
                self.serial_port.write(full_command.encode('utf-8'))
            except Exception as e:
                pass  # Connection errors handled elsewhere

    def send_inversion_command(self, motor):
        state = 1 if (self.invert_dir_lh.get() if motor == 'L' else self.invert_dir_rh.get()) else 0
        if self.operation_mode.get() == "Online" and self.is_connected:
            try:
                command = f"INVERT,{motor},{state}\n"
                self.serial_port.write(command.encode('utf-8'))
            except Exception as e:
                pass  # Connection errors handled elsewhere

    def read_serial_data(self):
        while self.is_connected:
            try:
                if self.serial_port and self.serial_port.in_waiting:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    
                    # Procesar datos de telemetría
                    if line.startswith("DATA,") or (',' in line and len(line.split(',')) >= 4):
                        # Remover prefijo "DATA," si existe
                        if line.startswith("DATA,"):
                            line = line[5:]  # Remover "DATA,"
                        
                        parts = line.split(',')
                        if len(parts) >= 4:
                            try:
                                pwm_lh, pwm_rh, pulses_lh, pulses_rh = parts[:4]
                                # Validar que son números
                                pwm_lh_val = int(pwm_lh)
                                pwm_rh_val = int(pwm_rh)
                                pulses_lh_val = int(pulses_lh)
                                pulses_rh_val = int(pulses_rh)
                                
                                # Actualizar variables de telemetría
                                # Ya no necesitamos rpm_lh/rpm_rh, PWM Actual usa pin_states
                                self.telemetry_vars['pulses_lh'].set(f"{pulses_lh_val}")
                                self.telemetry_vars['pulses_rh'].set(f"{pulses_rh_val}")
                                
                                # Actualizar estados de pines para tabla (esto es lo que se muestra en PWM Actual)
                                self.pin_states['pwm_lh'].set(pwm_lh)
                                self.pin_states['pwm_rh'].set(pwm_rh)
                                
                                # Calcular velocidad estimada (consistente)
                                circumference_m = (self.wheel_diameter_cm / 100.0) * math.pi
                                # Convertir PWM a RPM estimado (PWM/255 * velocidad_max_estimada)
                                max_rpm = 200  # RPM máximo estimado
                                rpm_lh_calc = (pwm_lh_val / 255.0) * max_rpm
                                rpm_rh_calc = (pwm_rh_val / 255.0) * max_rpm
                                speed_lh = (rpm_lh_calc / 60.0) * circumference_m
                                speed_rh = (rpm_rh_calc / 60.0) * circumference_m
                                
                                self.telemetry_vars['speed_lh'].set(f"{speed_lh:.2f}")
                                self.telemetry_vars['speed_rh'].set(f"{speed_rh:.2f}")
                                
                            except ValueError as e:
                                pass  # Parsing errors are common during connection
                    else:
                        # Otros datos recibidos - no necesitamos debug
                        pass
                    
                    # Forzar actualización de GUI
                    self.root.update_idletasks()
                time.sleep(0.01)
            except (serial.SerialException, TypeError, ValueError) as e:
                if self.is_connected: 
                    self.disconnect()
                break

    def update_ui_for_mode(self):
        is_offline = self.operation_mode.get() == "Offline"
        
        # Solo resetear telemetría si se cambia a offline O si no está conectado
        if is_offline or not self.is_connected:
            for var in self.telemetry_vars.values():
                var.set("N/A" if is_offline else "0.00")
            
            # Solo resetear PWM si ya se ha intentado una conexión (no en inicialización)
            # O si se cambia explícitamente a modo offline
            if is_offline and hasattr(self, 'serial_port'):
                self.pin_states['pwm_lh'].set("0")
                self.pin_states['pwm_rh'].set("0")
                
        if is_offline and self.is_connected:
            self.disconnect()
        
        new_state = "disabled" if is_offline else "normal"
        self.connect_button.config(state=new_state)
        self.force_connect_button.config(state=new_state)
        self.refresh_button.config(state=new_state)
        
        combo_state = "disabled" if is_offline else "readonly"
        self.port_combobox.config(state=combo_state)
        self.baud_rate_combobox.config(state=combo_state)

    def setup_styles(self):
        """Configurar estilos para modo claro y oscuro"""
        # Definir colores para ambos modos
        self.light_colors = {
            'bg': '#F0F0F0',
            'fg': '#000000',
            'select_bg': '#0078D4',
            'select_fg': '#FFFFFF',
            'entry_bg': '#FFFFFF',
            'entry_fg': '#000000',
            'button_bg': '#E1E1E1',
            'button_fg': '#000000',
            'frame_bg': '#F0F0F0'
        }
        
        self.dark_colors = {
            'bg': '#2B2B2B',
            'fg': '#FFFFFF',
            'select_bg': '#404040',
            'select_fg': '#FFFFFF',
            'entry_bg': '#404040',
            'entry_fg': '#FFFFFF',
            'button_bg': '#404040',
            'button_fg': '#FFFFFF',
            'frame_bg': '#2B2B2B'
        }
        
        # Aplicar tema inicial
        self.apply_theme()

    def apply_theme(self):
        """Aplicar tema actual (claro u oscuro)"""
        colors = self.dark_colors if self.dark_mode.get() else self.light_colors
        
        # Configurar ventana principal
        self.root.configure(bg=colors['bg'])
        
        # Configurar estilos de ttk
        self.style.theme_use('clam')  # Usar tema clam como base
        
        # Configurar estilos básicos
        self.style.configure("TLabel", 
                           background=colors['bg'], 
                           foreground=colors['fg'], 
                           font=("Segoe UI", 10))
        
        self.style.configure("TButton", 
                           background=colors['button_bg'], 
                           foreground=colors['button_fg'], 
                           font=("Segoe UI", 10),
                           borderwidth=1)
        
        self.style.configure("TLabelframe", 
                           background=colors['bg'], 
                           borderwidth=2)
        
        self.style.configure("TLabelframe.Label", 
                           background=colors['bg'], 
                           foreground=colors['fg'], 
                           font=("Segoe UI", 11, "bold"))
        
        self.style.configure("Header.TLabel", 
                           background=colors['bg'], 
                           foreground=colors['fg'], 
                           font=("Segoe UI", 12, "bold"))
        
        self.style.configure("Stop.TButton", 
                           background=colors['button_bg'], 
                           foreground="red", 
                           font=("Segoe UI", 10, "bold"))
        
        self.style.configure("TFrame", 
                           background=colors['bg'])
        
        self.style.configure("TCombobox", 
                           fieldbackground=colors['entry_bg'], 
                           background=colors['button_bg'], 
                           foreground=colors['fg'])
        
        self.style.configure("TCheckbutton", 
                           background=colors['bg'], 
                           foreground=colors['fg'])
        
        self.style.configure("TRadiobutton", 
                           background=colors['bg'], 
                           foreground=colors['fg'])
        
        self.style.configure("TScale", 
                           background=colors['bg'])
        
        # Configurar matplotlib para modo oscuro/claro
        if hasattr(self, 'fig'):
            self.update_graph_theme()

    def update_graph_theme(self):
        """Actualizar tema de los gráficos"""
        colors = self.dark_colors if self.dark_mode.get() else self.light_colors
        
        # Configurar colores de la figura
        self.fig.patch.set_facecolor(colors['bg'])
        
        # Configurar colores de los ejes
        for ax in [self.ax1, self.ax2]:
            ax.set_facecolor(colors['bg'])
            ax.tick_params(colors=colors['fg'])
            ax.xaxis.label.set_color(colors['fg'])
            ax.yaxis.label.set_color(colors['fg'])
            ax.title.set_color(colors['fg'])
            
            # Configurar colores de la cuadrícula
            ax.grid(True, alpha=0.3, color=colors['fg'])
            
            # Configurar leyenda
            legend = ax.get_legend()
            if legend:
                legend.get_frame().set_facecolor(colors['bg'])
                for text in legend.get_texts():
                    text.set_color(colors['fg'])
        
        # Actualizar título principal
        self.fig.suptitle('Telemetría del Robot en Tiempo Real', 
                         fontsize=14, fontweight='bold', color=colors['fg'])
        
        # Redibujar canvas
        if hasattr(self, 'canvas'):
            self.canvas.draw()

    def toggle_dark_mode(self):
        """Alternar entre modo oscuro y claro"""
        self.apply_theme()

    def setup_keyboard_control(self):
        """Configurar eventos de teclado para control del robot"""
        self.root.focus_set()  # Hacer que la ventana pueda recibir eventos de teclado
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.bind('<KeyRelease>', self.on_key_release)
        self.root.bind('<FocusIn>', lambda e: self.root.focus_set())

    def on_key_press(self, event):
        """Manejar eventos de tecla presionada - comportamiento como botones virtuales"""
        if not self.keyboard_control_enabled.get() or not self.is_connected:
            return
            
        key = event.keysym.lower()
        
        # Evitar repeticiones de la misma tecla
        if key in self.keys_pressed:
            return
            
        self.keys_pressed.add(key)
        
        # Manejar teclas especiales
        if key == 'space':  # STOP inmediato
            self.stop_keyboard_movement()
            return
        elif key == 'plus' or key == 'equal':  # Aumentar velocidad base
            self.keyboard_speed = min(255, self.keyboard_speed + 10)
            self.update_keyboard_status()
            return
        elif key == 'minus':  # Disminuir velocidad base
            self.keyboard_speed = max(10, self.keyboard_speed - 10)
            self.update_keyboard_status()
            return
        
        # Manejar teclas de movimiento
        if key in ['up', 'w']:  # Equivale a AVANZAR+
            self.handle_forward_key()
        elif key in ['down', 's']:  # Equivale a AVANZAR- / RETROCEDER
            self.handle_backward_key()
        elif key in ['left', 'a']:  # Girar izquierda
            self.handle_turn_key("LEFT")
        elif key in ['right', 'd']:  # Girar derecha
            self.handle_turn_key("RIGHT")

    def on_key_release(self, event):
        """Manejar eventos de tecla liberada"""
        if not self.keyboard_control_enabled.get() or not self.is_connected:
            return
            
        key = event.keysym.lower()
        self.keys_pressed.discard(key)
        
        # Detener timers de repetición cuando se suelta la tecla
        if key in ['up', 'w', 'down', 's', 'left', 'a', 'right', 'd']:
            if self.keyboard_repeat_timer:
                self.root.after_cancel(self.keyboard_repeat_timer)
                self.keyboard_repeat_timer = None
            
            # Si no hay más teclas de movimiento, detener
            movement_keys = {'up', 'down', 'left', 'right', 'w', 'a', 's', 'd'}
            if not (self.keys_pressed & movement_keys):
                self.stop_keyboard_movement()

    def handle_forward_key(self):
        """Manejar tecla hacia arriba - equivale a AVANZAR+"""
        if self.is_reversing:
            # Si estaba en reversa, cambiar a forward y resetear PWM
            self.is_reversing = False
            self.forward_pwm = 0
        
        # Incrementar PWM como el botón AVANZAR+
        self.send_robot_command("FORWARD+")
        self.current_direction = "FORWARD"
        
        # Configurar repetición automática
        self.schedule_key_repeat("FORWARD+")

    def handle_backward_key(self):
        """Manejar tecla hacia abajo - equivale a AVANZAR- o RETROCEDER"""
        if not self.is_reversing and self.forward_pwm > 0:
            # Si está avanzando, decrementar PWM (AVANZAR-)
            self.send_robot_command("FORWARD-")
            self.current_direction = "FORWARD"
        else:
            # Si PWM llegó a 0 o ya está en reversa, cambiar a retroceder
            if not self.is_reversing:
                self.is_reversing = True
                self.forward_pwm = 0
            
            # Incrementar PWM en reversa
            reverse_speed = min(self.keyboard_speed, self.forward_pwm + 10)
            self.send_robot_command(f"BACKWARD,{reverse_speed}")
            self.forward_pwm = reverse_speed
            self.current_direction = "BACKWARD"
        
        # Configurar repetición automática
        command = "FORWARD-" if not self.is_reversing else "BACKWARD"
        self.schedule_key_repeat(command)

    def handle_turn_key(self, direction):
        """Manejar teclas de giro"""
        speed = int(self.turn_speed_slider.get())
        self.send_robot_command(f"{direction},{speed}")
        self.current_direction = direction
        
        # Configurar repetición automática
        self.schedule_key_repeat(f"{direction},{speed}")

    def schedule_key_repeat(self, command):
        """Programar repetición automática de comando"""
        if self.keyboard_repeat_timer:
            self.root.after_cancel(self.keyboard_repeat_timer)
        
        # Repetir cada 200ms para comportamiento similar a mantener presionado el botón
        self.keyboard_repeat_timer = self.root.after(200, lambda: self.repeat_key_command(command))

    def repeat_key_command(self, command):
        """Repetir comando mientras la tecla esté presionada"""
        # Verificar si la tecla correspondiente sigue presionada
        movement_keys = {'up', 'down', 'left', 'right', 'w', 'a', 's', 'd'}
        if not (self.keys_pressed & movement_keys):
            return
        
        # Ejecutar comando según el tipo
        if command == "FORWARD+":
            if 'up' in self.keys_pressed or 'w' in self.keys_pressed:
                self.send_robot_command("FORWARD+")
                self.schedule_key_repeat(command)
        elif command == "FORWARD-":
            if 'down' in self.keys_pressed or 's' in self.keys_pressed:
                if not self.is_reversing and self.forward_pwm > 0:
                    self.send_robot_command("FORWARD-")
                    self.schedule_key_repeat("FORWARD-")
                else:
                    # Cambiar a retroceder
                    self.handle_backward_key()
        elif command == "BACKWARD":
            if 'down' in self.keys_pressed or 's' in self.keys_pressed:
                reverse_speed = min(self.keyboard_speed, self.forward_pwm + 10)
                self.send_robot_command(f"BACKWARD,{reverse_speed}")
                self.forward_pwm = reverse_speed
                self.schedule_key_repeat("BACKWARD")
        elif command.startswith("LEFT") or command.startswith("RIGHT"):
            direction = command.split(',')[0]
            if ('left' in self.keys_pressed or 'a' in self.keys_pressed) and direction == "LEFT":
                self.send_robot_command(command)
                self.schedule_key_repeat(command)
            elif ('right' in self.keys_pressed or 'd' in self.keys_pressed) and direction == "RIGHT":
                self.send_robot_command(command)
                self.schedule_key_repeat(command)

    def stop_keyboard_movement(self):
        """Detener movimiento del teclado"""
        if self.keyboard_repeat_timer:
            self.root.after_cancel(self.keyboard_repeat_timer)
            self.keyboard_repeat_timer = None
        
        self.send_robot_command("STOP")
        self.keys_pressed.clear()
        self.is_moving = False
        self.is_reversing = False
        self.current_direction = None
        self.update_keyboard_status()

    def update_keyboard_status(self):
        """Actualizar la etiqueta de estado del control por teclado"""
        status_text = f"PWM: {self.forward_pwm}"
        
        if self.current_direction:
            direction_text = "REVERSA" if self.is_reversing else self.current_direction
            status_text += f" | Dirección: {direction_text}"
        
        if self.keys_pressed:
            pressed_keys = ", ".join(sorted(self.keys_pressed))
            status_text += f" | Teclas: {pressed_keys}"
            
        self.keyboard_status_label.config(text=status_text)

    def on_closing(self):
        # Cancelar timer de teclado si está activo
        if hasattr(self, 'keyboard_repeat_timer') and self.keyboard_repeat_timer:
            self.root.after_cancel(self.keyboard_repeat_timer)
            
        if self.is_connected:
            self.send_robot_command("STOP")
            time.sleep(0.1)
            self.disconnect()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MotorControlGUI(root)
    root.mainloop()