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
        self.root.title("Control de Robot Diferencial - USB Serial")
        self.root.geometry("1400x1000")  # Tamaño más conservador
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # --- Variables de Estado ---
        self.serial_port = None
        self.is_connected = False
        self.reading_thread = None
        self.data_lock = threading.Lock()  # Lock para acceso thread-safe a datos
        self.operation_mode = tk.StringVar(value="Offline")
        self.wheel_diameter_cm = 22.0
        
        # --- Variable para controlar SPEED de avance ---
        self.forward_speed = 0  # SPEED inicial SEGURO - empieza en 0

        # --- Buffer de comandos para ejecución secuencial ---
        self.command_buffer = deque()
        self.is_executing_buffer = False
        self.buffer_timer = None
        
        # --- Estado del robot diferencial ---
        self.current_speed_lh = 0
        self.current_speed_rh = 0
        self.is_turning = False
        self.turn_direction = None

        # --- Datos para gráficos de telemetría ---
        self.max_data_points = 100  # Número máximo de puntos en el gráfico
        self.time_data = deque(maxlen=self.max_data_points)
        self.speed_lh_data = deque(maxlen=self.max_data_points)
        self.speed_rh_data = deque(maxlen=self.max_data_points)
        self.speed_lh_rpm_data = deque(maxlen=self.max_data_points)
        self.speed_rh_rpm_data = deque(maxlen=self.max_data_points)
        
        # --- Nuevos datos de Tacómetros y PID ---
        self.rpm_lh_data = deque(maxlen=self.max_data_points)
        self.rpm_rh_data = deque(maxlen=self.max_data_points)
        self.kmh_lh_data = deque(maxlen=self.max_data_points)
        self.kmh_rh_data = deque(maxlen=self.max_data_points)
        self.pulses_lh_data = deque(maxlen=self.max_data_points)
        self.pulses_rh_data = deque(maxlen=self.max_data_points)
        
        # --- Datos PID ---
        self.pid_enabled_data = deque(maxlen=self.max_data_points)
        self.target_lh_data = deque(maxlen=self.max_data_points)
        self.target_rh_data = deque(maxlen=self.max_data_points)
        self.feedback_lh_data = deque(maxlen=self.max_data_points)
        self.feedback_rh_data = deque(maxlen=self.max_data_points)
        self.error_lh_data = deque(maxlen=self.max_data_points)
        self.error_rh_data = deque(maxlen=self.max_data_points)
        
        # --- Datos de Seguridad ---
        self.safety_stop_data = deque(maxlen=self.max_data_points)
        
        self.start_time = time.time()

        # --- Variables para control por teclado ---
        self.keyboard_control_enabled = tk.BooleanVar(value=True)
        self.keys_pressed = set()  # Conjunto de teclas actualmente presionadas
        
        # Limpiar cualquier estado previo problemático
        self.is_executing_buffer = False
        if hasattr(self, 'command_buffer'):
            self.command_buffer.clear()
        self.keyboard_speed = 100  # Velocidad base para control por teclado (restaurado a 100)
        self.is_moving = False  # Flag para evitar comandos duplicados
        
        # Variables para emular comportamiento de botones virtuales
        self.keyboard_repeat_timer = None  # Timer para repetición de teclas
        self.current_direction = None  # Dirección actual del movimiento
        self.is_reversing = False  # Flag para indicar si está en modo reversa

        # --- Variables para modo oscuro ---
        self.dark_mode = tk.BooleanVar(value=False)
        
        # --- Variables para modo de control ---
        self.control_mode = tk.StringVar(value="Lazo Abierto")  # "Lazo Abierto" o "Lazo Cerrado"
        self.open_loop_mode = True

        # --- Variables de Telemetría y Estado ---
        self.telemetry_vars = {
            'rpm_lh': tk.StringVar(value="N/A"), 'rpm_rh': tk.StringVar(value="N/A"),
            'kmh_lh': tk.StringVar(value="N/A"), 'kmh_rh': tk.StringVar(value="N/A"),
            'pulses_lh': tk.StringVar(value="N/A"), 'pulses_rh': tk.StringVar(value="N/A"),
            'speed_lh': tk.StringVar(value="N/A"), 'speed_rh': tk.StringVar(value="N/A"),
            # Variables PID
            'pid_enabled': tk.StringVar(value="No"), 'target_lh': tk.StringVar(value="N/A"),
            'target_rh': tk.StringVar(value="N/A"), 'feedback_lh': tk.StringVar(value="N/A"),
            'feedback_rh': tk.StringVar(value="N/A"), 'error_lh': tk.StringVar(value="N/A"),
            'error_rh': tk.StringVar(value="N/A"),
            # Variables de estado de pines ENABLE y DIR
            'enable_lh': tk.StringVar(value="� HIGH"), 'enable_rh': tk.StringVar(value="� HIGH"),
            'dir_lh': tk.StringVar(value="🟢 HIGH"), 'dir_rh': tk.StringVar(value="🟢 HIGH"),
            # Variable de Seguridad
            'safety_stop': tk.StringVar(value="No"),
            # Variable de Modo de Control
            'control_mode': tk.StringVar(value="Lazo Abierto"),
            # Backward compatibility for old references
            'stop_lh': tk.StringVar(value="🟢 HIGH"), 'stop_rh': tk.StringVar(value="🟢 HIGH"),
            'brake_lh': tk.StringVar(value="🟢 LOW"), 'brake_rh': tk.StringVar(value="🟢 LOW")
        }
        self.pin_states = {
            'speed_lh': tk.StringVar(value="0"), 'dir_lh': tk.StringVar(value="HIGH"),
            'enable_lh': tk.StringVar(value="HIGH"), 
            'speed_rh': tk.StringVar(value="0"), 'dir_rh': tk.StringVar(value="HIGH"),
            'enable_rh': tk.StringVar(value="HIGH"),
            # Backward compatibility aliases
            'pwm_lh': tk.StringVar(value="0"), 'pwm_rh': tk.StringVar(value="0"),
            'stop_lh': tk.StringVar(value="HIGH"), 'stop_rh': tk.StringVar(value="HIGH"),
            'brake_lh': tk.StringVar(value="LOW"), 'brake_rh': tk.StringVar(value="LOW")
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
        
        # Ejecutar diagnóstico USB automáticamente al iniciar
        self.diagnose_usb_connection()
        
        # --- Configurar control por teclado ---
        self.setup_keyboard_control()

    def create_connection_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Conexión USB Serial", padding="10")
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
        self.baud_rate_combobox.set('115200')  # USB Serial típicamente a 115200
        self.baud_rate_combobox.grid(row=1, column=1, sticky="ew", padx=5)

        self.refresh_button = ttk.Button(frame, text="Refrescar", command=self.refresh_ports)
        self.refresh_button.grid(row=1, column=2, sticky="ew", padx=5)

        self.connect_button = ttk.Button(frame, text="Conectar", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=3, sticky="ew")
        
        self.force_connect_button = ttk.Button(frame, text="Conectar Directo", command=self.force_connection)
        self.force_connect_button.grid(row=2, column=3, sticky="ew", pady=(2, 0))
        
        # Botón de test COM6
        self.test_com6_button = ttk.Button(frame, text="Test COM6", command=self.test_com6_connection)
        self.test_com6_button.grid(row=3, column=2, sticky="ew", pady=(2, 0))
        
        # Botón de diagnóstico USB
        self.diagnose_button = ttk.Button(frame, text="🔍 Diagnóstico USB", command=self.diagnose_usb_connection)
        self.diagnose_button.grid(row=3, column=3, sticky="ew", pady=(2, 0))

        self.connection_status = tk.StringVar(value="Estado: Desconectado")
        ttk.Label(frame, textvariable=self.connection_status, anchor="center").grid(row=4, column=0, columnspan=4, sticky="ew", pady=(5,0))

    def create_mode_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Modo", padding="10")
        frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # Modo de operación (Online/Offline)
        op_frame = ttk.Frame(frame)
        op_frame.pack(fill="x", pady=(0, 5))
        ttk.Radiobutton(op_frame, text="Offline", variable=self.operation_mode, value="Offline", command=self.update_ui_for_mode).pack(side="left", expand=True)
        ttk.Radiobutton(op_frame, text="Online", variable=self.operation_mode, value="Online", command=self.update_ui_for_mode).pack(side="left", expand=True)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo de Control (Lazo Abierto/Cerrado)
        control_frame = ttk.Frame(frame)
        control_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(control_frame, text="Control:", font=("Arial", 8, "bold")).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔓 Lazo Abierto", variable=self.control_mode, value="Lazo Abierto", command=self.change_control_mode).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔒 Lazo Cerrado (PID)", variable=self.control_mode, value="Lazo Cerrado", command=self.change_control_mode).pack(anchor="w")
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo oscuro
        ttk.Checkbutton(frame, text="🌙 Modo Oscuro", variable=self.dark_mode, command=self.toggle_dark_mode).pack(anchor="w")

    def create_control_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Controles del Robot", padding="10")
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        
        # Controles de avance con PWM variable
        forward_frame = ttk.Frame(frame)
        forward_frame.pack(fill="x", pady=2)
        ttk.Button(forward_frame, text="▲+\nAvanzar+", command=lambda: self.send_robot_command("FORWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(forward_frame, text="▲-\nAvanzar-", command=lambda: self.send_robot_command("FORWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar PWM actual de avance
        self.forward_speed_label = ttk.Label(frame, text=f"SPEED Avance: {self.forward_speed}")
        self.forward_speed_label.pack(fill="x", pady=2)
        
        turn_frame = ttk.Frame(frame)
        turn_frame.pack(fill="x", pady=2)
        ttk.Button(turn_frame, text="◄ Girar LH", command=lambda: self.send_robot_command("LEFT")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(turn_frame, text="Girar RH ►", command=lambda: self.send_robot_command("RIGHT")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        ttk.Button(frame, text="▼\nRetroceder", command=lambda: self.send_robot_command("BACKWARD")).pack(fill="x", pady=2)
        ttk.Button(frame, text="■\nPARADA", command=lambda: self.send_robot_command("STOP"), style="Stop.TButton").pack(fill="x", pady=(10, 2))
        
        settings_frame = ttk.LabelFrame(frame, text="Ajustes", padding="10")
        settings_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Label(settings_frame, text="Velocidad Giro/Reversa:").pack(fill="x")
        self.turn_speed_slider = ttk.Scale(settings_frame, from_=5, to=50, orient="horizontal")
        self.turn_speed_slider.set(12)  # Cambiar de 100 a 12
        self.turn_speed_slider.pack(fill="x", pady=(0, 10))
        
        ttk.Checkbutton(settings_frame, text="Invertir Dir. LH", variable=self.invert_dir_lh, command=lambda: self.send_inversion_command('L')).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Invertir Dir. RH", variable=self.invert_dir_rh, command=lambda: self.send_inversion_command('R')).pack(anchor="w")
        
        # --- Control PID ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control PID:", font=font.Font(weight="bold")).pack(anchor="w")
        
        pid_control_frame = ttk.Frame(settings_frame)
        pid_control_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(pid_control_frame, text="PID ON", command=self.enable_pid).pack(side="left", padx=(0,5))
        ttk.Button(pid_control_frame, text="PID OFF", command=self.disable_pid).pack(side="left", padx=5)
        
        # Target controls
        target_frame = ttk.Frame(settings_frame)
        target_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(target_frame, text="Target LH:").pack(side="left")
        self.target_lh_entry = ttk.Entry(target_frame, width=6)
        self.target_lh_entry.pack(side="left", padx=(5, 10))
        self.target_lh_entry.insert(0, "15.0")
        
        ttk.Label(target_frame, text="Target RH:").pack(side="left")
        self.target_rh_entry = ttk.Entry(target_frame, width=6)
        self.target_rh_entry.pack(side="left", padx=(5, 10))
        self.target_rh_entry.insert(0, "15.0")
        
        ttk.Button(target_frame, text="Set Target", command=self.set_pid_target).pack(side="left", padx=(5, 0))
        
        # PID tuning
        tune_frame = ttk.Frame(settings_frame)
        tune_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(tune_frame, text="Kp:").pack(side="left")
        self.kp_entry = ttk.Entry(tune_frame, width=6)
        self.kp_entry.pack(side="left", padx=(2, 5))
        self.kp_entry.insert(0, "0.15")
        
        ttk.Label(tune_frame, text="Ki:").pack(side="left")
        self.ki_entry = ttk.Entry(tune_frame, width=6)
        self.ki_entry.pack(side="left", padx=(2, 5))
        self.ki_entry.insert(0, "0.7")
        
        ttk.Label(tune_frame, text="Kd:").pack(side="left")
        self.kd_entry = ttk.Entry(tune_frame, width=6)
        self.kd_entry.pack(side="left", padx=(2, 5))
        self.kd_entry.insert(0, "0.001")
        
        ttk.Button(tune_frame, text="Tune", command=self.tune_pid).pack(side="left", padx=(5, 0))
        
        # --- Control Velocidad Analógica (Lazo Abierto) ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control Velocidad Analógica:", font=font.Font(weight="bold")).pack(anchor="w")
        
        analog_frame = ttk.Frame(settings_frame)
        analog_frame.pack(fill="x", pady=(5, 0))
        
        # Sliders para control independiente de cada motor
        ttk.Label(analog_frame, text="Motor LH (0-255):").pack(anchor="w")
        self.analog_lh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_lh_slider.pack(fill="x", pady=(0, 5))
        
        ttk.Label(analog_frame, text="Motor RH (0-255):").pack(anchor="w")
        self.analog_rh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_rh_slider.pack(fill="x", pady=(0, 5))
        
        # Botones de control rápido
        analog_buttons_frame = ttk.Frame(analog_frame)
        analog_buttons_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(analog_buttons_frame, text="Stop", command=self.analog_stop).pack(side="left", padx=(0, 5))
        ttk.Button(analog_buttons_frame, text="Sync", command=self.analog_sync).pack(side="left", padx=5)
        ttk.Button(analog_buttons_frame, text="Forward 128", command=self.analog_forward_half).pack(side="left", padx=5)
        
        # --- Control por teclado ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control por Teclado:", font=font.Font(weight="bold")).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Habilitar control por teclado", variable=self.keyboard_control_enabled).pack(anchor="w")
        
        # Etiquetas de ayuda para las teclas
        help_text = "↑: Avanzar+ | ↓: Avanzar-/Retroceder | ←→: Girar | Espacio: Parar"
        ttk.Label(settings_frame, text=help_text, font=("Segoe UI", 8), foreground="gray").pack(anchor="w", pady=(2, 0))
        
        # Estado del control por teclado
        self.keyboard_status_label = ttk.Label(settings_frame, text=f"SPEED: {self.forward_speed}", font=("Segoe UI", 8))
        self.keyboard_status_label.pack(anchor="w", pady=(2, 0))

    def create_telemetry_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Telemetría y Estados", padding="10")
        frame.grid(row=0, column=1, sticky="nsew")
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=1)
        
        # Sección de telemetría
        ttk.Label(frame, text="Motor Izquierdo (LH)", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0,5))
        ttk.Label(frame, text="Motor Derecho (RH)", style="Header.TLabel").grid(row=0, column=2, columnspan=2, pady=(0,5))
        
        # Etiquetas actualizadas con nuevos datos de Tacómetros
        labels = ["SPEED Actual:", "RPM:", "Velocidad (km/h):", "Pulsos Totales:", "Velocidad (m/s):"]
        vars_lh = [self.pin_states['speed_lh'], self.telemetry_vars['rpm_lh'], self.telemetry_vars['kmh_lh'], 
                   self.telemetry_vars['pulses_lh'], self.telemetry_vars['speed_lh']]
        vars_rh = [self.pin_states['speed_rh'], self.telemetry_vars['rpm_rh'], self.telemetry_vars['kmh_rh'],
                   self.telemetry_vars['pulses_rh'], self.telemetry_vars['speed_rh']]
        
        for i, label in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=i+1, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=vars_lh[i]).grid(row=i+1, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=i+1, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=vars_rh[i]).grid(row=i+1, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+1, column=0, columnspan=4, sticky="ew", pady=10)
        
        # **NUEVA SECCIÓN: Estado Real de Pines STOP/BRAKE desde Telemetría**
        ttk.Label(frame, text="Estado Real Pines STOP/BRAKE (Telemetría)", style="Header.TLabel").grid(row=len(labels)+2, column=0, columnspan=4, pady=(5,5))
        
        # Etiquetas para ENABLE y DIR desde telemetría real
        enable_dir_labels = ["Pin ENABLE:", "Pin DIR:"]
        enable_dir_vars_lh = [self.telemetry_vars['enable_lh'], self.telemetry_vars['dir_lh']]
        enable_dir_vars_rh = [self.telemetry_vars['enable_rh'], self.telemetry_vars['dir_rh']]
        
        for i, label in enumerate(enable_dir_labels):
            ttk.Label(frame, text=label).grid(row=len(labels)+3+i, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=enable_dir_vars_lh[i]).grid(row=len(labels)+3+i, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=len(labels)+3+i, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=enable_dir_vars_rh[i]).grid(row=len(labels)+3+i, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+5, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de estados de pines integrada
        ttk.Label(frame, text="Estado Lógico de Pines (Comandos)", style="Header.TLabel").grid(row=len(labels)+6, column=0, columnspan=4, pady=(5,5))
        
        headers = ["Pin", "Motor LH", "Motor RH"]
        for i, header in enumerate(headers):
            ttk.Label(frame, text=header, font=font.Font(weight="bold")).grid(row=len(labels)+7, column=i, padx=5, pady=2)
        
        pins = ["SPEED", "DIR", "ENABLE"]
        for i, pin in enumerate(pins):
            ttk.Label(frame, text=pin).grid(row=len(labels)+8+i, column=0, padx=5, pady=2, sticky="w")
        
        for i, pin in enumerate(['speed_lh', 'dir_lh', 'enable_lh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=len(labels)+8+i, column=1, padx=5, pady=2)
        
        for i, pin in enumerate(['speed_rh', 'dir_rh', 'enable_rh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=len(labels)+8+i, column=2, padx=5, pady=2)
            
        # Separador para sección PID
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+12, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de información PID
        ttk.Label(frame, text="Información Control PID", style="Header.TLabel").grid(row=len(labels)+13, column=0, columnspan=4, pady=(5,5))
        
        pid_labels = ["PID Activo:", "Target:", "Feedback:", "Error:"]
        pid_vars_lh = [self.telemetry_vars['pid_enabled'], self.telemetry_vars['target_lh'], 
                       self.telemetry_vars['feedback_lh'], self.telemetry_vars['error_lh']]
        pid_vars_rh = [self.telemetry_vars['pid_enabled'], self.telemetry_vars['target_rh'],
                       self.telemetry_vars['feedback_rh'], self.telemetry_vars['error_rh']]
        
        for i, label in enumerate(pid_labels):
            ttk.Label(frame, text=label).grid(row=len(labels)+14+i, column=0, sticky="w", padx=5, pady=2)
            if i == 0:  # PID Activo se muestra solo una vez
                ttk.Label(frame, textvariable=pid_vars_lh[i]).grid(row=len(labels)+14+i, column=1, columnspan=3, sticky="w", padx=5, pady=2)
            else:
                ttk.Label(frame, textvariable=pid_vars_lh[i]).grid(row=len(labels)+14+i, column=1, sticky="e", padx=5, pady=2)
                ttk.Label(frame, text=label).grid(row=len(labels)+14+i, column=2, sticky="w", padx=20, pady=2)
                ttk.Label(frame, textvariable=pid_vars_rh[i]).grid(row=len(labels)+14+i, column=3, sticky="e", padx=5, pady=2)

        # --- Variables para sistema de rampa suave ---
        self.ramp_enabled = True  # Activar rampa suave por defecto
        self.ramp_step = 2  # Incrementos de 2 por paso de rampa (seg�n requerimiento)
        self.ramp_delay = 80  # 80ms entre pasos (suave pero responsivo)
        self.target_speed_lh = 0  # Velocidad objetivo LH
        self.target_speed_rh = 0  # Velocidad objetivo RH
        self.current_ramp_speed_lh = 0  # Velocidad actual en rampa LH
        self.current_ramp_speed_rh = 0  # Velocidad actual en rampa RH
        self.ramp_timer = None  # Timer para rampa
        self.is_ramping = False  # Flag para evitar rampas múltiples
        
        self.start_time = time.time()

        # --- Variables para control por teclado ---
        self.keyboard_control_enabled = tk.BooleanVar(value=True)
        self.keys_pressed = set()  # Conjunto de teclas actualmente presionadas
        
        # Limpiar cualquier estado previo problemático
        self.is_executing_buffer = False
        if hasattr(self, 'command_buffer'):
            self.command_buffer.clear()
        self.keyboard_speed = 100  # Velocidad base para control por teclado (restaurado a 100)
        self.is_moving = False  # Flag para evitar comandos duplicados
        
        # Variables para emular comportamiento de botones virtuales
        self.keyboard_repeat_timer = None  # Timer para repetición de teclas
        self.current_direction = None  # Dirección actual del movimiento
        self.is_reversing = False  # Flag para indicar si está en modo reversa

        # --- Variables para modo oscuro ---
        self.dark_mode = tk.BooleanVar(value=False)
        
        # --- Variables para modo de control ---
        self.control_mode = tk.StringVar(value="Lazo Abierto")  # "Lazo Abierto" o "Lazo Cerrado"
        self.open_loop_mode = True

        # --- Variables de Telemetría y Estado ---
        self.telemetry_vars = {
            'rpm_lh': tk.StringVar(value="N/A"), 'rpm_rh': tk.StringVar(value="N/A"),
            'kmh_lh': tk.StringVar(value="N/A"), 'kmh_rh': tk.StringVar(value="N/A"),
            'pulses_lh': tk.StringVar(value="N/A"), 'pulses_rh': tk.StringVar(value="N/A"),
            'speed_lh': tk.StringVar(value="N/A"), 'speed_rh': tk.StringVar(value="N/A"),
            # Variables PID
            'pid_enabled': tk.StringVar(value="No"), 'target_lh': tk.StringVar(value="N/A"),
            'target_rh': tk.StringVar(value="N/A"), 'feedback_lh': tk.StringVar(value="N/A"),
            'feedback_rh': tk.StringVar(value="N/A"), 'error_lh': tk.StringVar(value="N/A"),
            'error_rh': tk.StringVar(value="N/A"),
            # Variables de estado de pines ENABLE y DIR
            'enable_lh': tk.StringVar(value="� HIGH"), 'enable_rh': tk.StringVar(value="� HIGH"),
            'dir_lh': tk.StringVar(value="🟢 HIGH"), 'dir_rh': tk.StringVar(value="🟢 HIGH"),
            # Variable de Seguridad
            'safety_stop': tk.StringVar(value="No"),
            # Variable de Modo de Control
            'control_mode': tk.StringVar(value="Lazo Abierto"),
            # Backward compatibility for old references
            'stop_lh': tk.StringVar(value="🟢 HIGH"), 'stop_rh': tk.StringVar(value="🟢 HIGH"),
            'brake_lh': tk.StringVar(value="🟢 LOW"), 'brake_rh': tk.StringVar(value="🟢 LOW")
        }
        self.pin_states = {
            'speed_lh': tk.StringVar(value="0"), 'dir_lh': tk.StringVar(value="HIGH"),
            'enable_lh': tk.StringVar(value="HIGH"), 
            'speed_rh': tk.StringVar(value="0"), 'dir_rh': tk.StringVar(value="HIGH"),
            'enable_rh': tk.StringVar(value="HIGH"),
            # Backward compatibility aliases
            'pwm_lh': tk.StringVar(value="0"), 'pwm_rh': tk.StringVar(value="0"),
            'stop_lh': tk.StringVar(value="HIGH"), 'stop_rh': tk.StringVar(value="HIGH"),
            'brake_lh': tk.StringVar(value="LOW"), 'brake_rh': tk.StringVar(value="LOW")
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
        
        # Ejecutar diagnóstico USB automáticamente al iniciar
        self.diagnose_usb_connection()
        
        # --- Configurar control por teclado ---
        self.setup_keyboard_control()

    def create_connection_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Conexión USB Serial", padding="10")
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
        self.baud_rate_combobox.set('115200')  # USB Serial típicamente a 115200
        self.baud_rate_combobox.grid(row=1, column=1, sticky="ew", padx=5)

        self.refresh_button = ttk.Button(frame, text="Refrescar", command=self.refresh_ports)
        self.refresh_button.grid(row=1, column=2, sticky="ew", padx=5)

        self.connect_button = ttk.Button(frame, text="Conectar", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=3, sticky="ew")
        
        self.force_connect_button = ttk.Button(frame, text="Conectar Directo", command=self.force_connection)
        self.force_connect_button.grid(row=2, column=3, sticky="ew", pady=(2, 0))
        
        # Botón de test COM6
        self.test_com6_button = ttk.Button(frame, text="Test COM6", command=self.test_com6_connection)
        self.test_com6_button.grid(row=3, column=2, sticky="ew", pady=(2, 0))
        
        # Botón de diagnóstico USB
        self.diagnose_button = ttk.Button(frame, text="🔍 Diagnóstico USB", command=self.diagnose_usb_connection)
        self.diagnose_button.grid(row=3, column=3, sticky="ew", pady=(2, 0))

        self.connection_status = tk.StringVar(value="Estado: Desconectado")
        ttk.Label(frame, textvariable=self.connection_status, anchor="center").grid(row=4, column=0, columnspan=4, sticky="ew", pady=(5,0))

    def create_mode_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Modo", padding="10")
        frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # Modo de operación (Online/Offline)
        op_frame = ttk.Frame(frame)
        op_frame.pack(fill="x", pady=(0, 5))
        ttk.Radiobutton(op_frame, text="Offline", variable=self.operation_mode, value="Offline", command=self.update_ui_for_mode).pack(side="left", expand=True)
        ttk.Radiobutton(op_frame, text="Online", variable=self.operation_mode, value="Online", command=self.update_ui_for_mode).pack(side="left", expand=True)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo de Control (Lazo Abierto/Cerrado)
        control_frame = ttk.Frame(frame)
        control_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(control_frame, text="Control:", font=("Arial", 8, "bold")).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔓 Lazo Abierto", variable=self.control_mode, value="Lazo Abierto", command=self.change_control_mode).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔒 Lazo Cerrado (PID)", variable=self.control_mode, value="Lazo Cerrado", command=self.change_control_mode).pack(anchor="w")
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo oscuro
        ttk.Checkbutton(frame, text="🌙 Modo Oscuro", variable=self.dark_mode, command=self.toggle_dark_mode).pack(anchor="w")

    def create_control_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Controles del Robot", padding="10")
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        
        # Controles de avance con PWM variable
        forward_frame = ttk.Frame(frame)
        forward_frame.pack(fill="x", pady=2)
        ttk.Button(forward_frame, text="▲+\nAvanzar+", command=lambda: self.send_robot_command("FORWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(forward_frame, text="▲-\nAvanzar-", command=lambda: self.send_robot_command("FORWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar PWM actual de avance
        self.forward_speed_label = ttk.Label(frame, text=f"SPEED Avance: {self.forward_speed}")
        self.forward_speed_label.pack(fill="x", pady=2)
        
        turn_frame = ttk.Frame(frame)
        turn_frame.pack(fill="x", pady=2)
        ttk.Button(turn_frame, text="◄ Girar LH", command=lambda: self.send_robot_command("LEFT")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(turn_frame, text="Girar RH ►", command=lambda: self.send_robot_command("RIGHT")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        ttk.Button(frame, text="▼\nRetroceder", command=lambda: self.send_robot_command("BACKWARD")).pack(fill="x", pady=2)
        ttk.Button(frame, text="■\nPARADA", command=lambda: self.send_robot_command("STOP"), style="Stop.TButton").pack(fill="x", pady=(10, 2))
        
        settings_frame = ttk.LabelFrame(frame, text="Ajustes", padding="10")
        settings_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Label(settings_frame, text="Velocidad Giro/Reversa:").pack(fill="x")
        self.turn_speed_slider = ttk.Scale(settings_frame, from_=5, to=50, orient="horizontal")
        self.turn_speed_slider.set(12)  # Cambiar de 100 a 12
        self.turn_speed_slider.pack(fill="x", pady=(0, 10))
        
        ttk.Checkbutton(settings_frame, text="Invertir Dir. LH", variable=self.invert_dir_lh, command=lambda: self.send_inversion_command('L')).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Invertir Dir. RH", variable=self.invert_dir_rh, command=lambda: self.send_inversion_command('R')).pack(anchor="w")
        
        # --- Control PID ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control PID:", font=font.Font(weight="bold")).pack(anchor="w")
        
        pid_control_frame = ttk.Frame(settings_frame)
        pid_control_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(pid_control_frame, text="PID ON", command=self.enable_pid).pack(side="left", padx=(0,5))
        ttk.Button(pid_control_frame, text="PID OFF", command=self.disable_pid).pack(side="left", padx=5)
        
        # Target controls
        target_frame = ttk.Frame(settings_frame)
        target_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(target_frame, text="Target LH:").pack(side="left")
        self.target_lh_entry = ttk.Entry(target_frame, width=6)
        self.target_lh_entry.pack(side="left", padx=(5, 10))
        self.target_lh_entry.insert(0, "15.0")
        
        ttk.Label(target_frame, text="Target RH:").pack(side="left")
        self.target_rh_entry = ttk.Entry(target_frame, width=6)
        self.target_rh_entry.pack(side="left", padx=(5, 10))
        self.target_rh_entry.insert(0, "15.0")
        
        ttk.Button(target_frame, text="Set Target", command=self.set_pid_target).pack(side="left", padx=(5, 0))
        
        # PID tuning
        tune_frame = ttk.Frame(settings_frame)
        tune_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(tune_frame, text="Kp:").pack(side="left")
        self.kp_entry = ttk.Entry(tune_frame, width=6)
        self.kp_entry.pack(side="left", padx=(2, 5))
        self.kp_entry.insert(0, "0.15")
        
        ttk.Label(tune_frame, text="Ki:").pack(side="left")
        self.ki_entry = ttk.Entry(tune_frame, width=6)
        self.ki_entry.pack(side="left", padx=(2, 5))
        self.ki_entry.insert(0, "0.7")
        
        ttk.Label(tune_frame, text="Kd:").pack(side="left")
        self.kd_entry = ttk.Entry(tune_frame, width=6)
        self.kd_entry.pack(side="left", padx=(2, 5))
        self.kd_entry.insert(0, "0.001")
        
        ttk.Button(tune_frame, text="Tune", command=self.tune_pid).pack(side="left", padx=(5, 0))
        
        # --- Control Velocidad Analógica (Lazo Abierto) ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control Velocidad Analógica:", font=font.Font(weight="bold")).pack(anchor="w")
        
        analog_frame = ttk.Frame(settings_frame)
        analog_frame.pack(fill="x", pady=(5, 0))
        
        # Sliders para control independiente de cada motor
        ttk.Label(analog_frame, text="Motor LH (0-255):").pack(anchor="w")
        self.analog_lh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_lh_slider.pack(fill="x", pady=(0, 5))
        
        ttk.Label(analog_frame, text="Motor RH (0-255):").pack(anchor="w")
        self.analog_rh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_rh_slider.pack(fill="x", pady=(0, 5))
        
        # Botones de control rápido
        analog_buttons_frame = ttk.Frame(analog_frame)
        analog_buttons_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(analog_buttons_frame, text="Stop", command=self.analog_stop).pack(side="left", padx=(0, 5))
        ttk.Button(analog_buttons_frame, text="Sync", command=self.analog_sync).pack(side="left", padx=5)
        ttk.Button(analog_buttons_frame, text="Forward 128", command=self.analog_forward_half).pack(side="left", padx=5)
        
        # --- Control por teclado ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control por Teclado:", font=font.Font(weight="bold")).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Habilitar control por teclado", variable=self.keyboard_control_enabled).pack(anchor="w")
        
        # Etiquetas de ayuda para las teclas
        help_text = "↑: Avanzar+ | ↓: Avanzar-/Retroceder | ←→: Girar | Espacio: Parar"
        ttk.Label(settings_frame, text=help_text, font=("Segoe UI", 8), foreground="gray").pack(anchor="w", pady=(2, 0))
        
        # Estado del control por teclado
        self.keyboard_status_label = ttk.Label(settings_frame, text=f"SPEED: {self.forward_speed}", font=("Segoe UI", 8))
        self.keyboard_status_label.pack(anchor="w", pady=(2, 0))

    def create_telemetry_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Telemetría y Estados", padding="10")
        frame.grid(row=0, column=1, sticky="nsew")
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=1)
        
        # Sección de telemetría
        ttk.Label(frame, text="Motor Izquierdo (LH)", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0,5))
        ttk.Label(frame, text="Motor Derecho (RH)", style="Header.TLabel").grid(row=0, column=2, columnspan=2, pady=(0,5))
        
        # Etiquetas actualizadas con nuevos datos de Tacómetros
        labels = ["SPEED Actual:", "RPM:", "Velocidad (km/h):", "Pulsos Totales:", "Velocidad (m/s):"]
        vars_lh = [self.pin_states['speed_lh'], self.telemetry_vars['rpm_lh'], self.telemetry_vars['kmh_lh'], 
                   self.telemetry_vars['pulses_lh'], self.telemetry_vars['speed_lh']]
        vars_rh = [self.pin_states['speed_rh'], self.telemetry_vars['rpm_rh'], self.telemetry_vars['kmh_rh'],
                   self.telemetry_vars['pulses_rh'], self.telemetry_vars['speed_rh']]
        
        for i, label in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=i+1, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=vars_lh[i]).grid(row=i+1, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=i+1, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=vars_rh[i]).grid(row=i+1, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+1, column=0, columnspan=4, sticky="ew", pady=10)
        
        # **NUEVA SECCIÓN: Estado Real de Pines STOP/BRAKE desde Telemetría**
        ttk.Label(frame, text="Estado Real Pines STOP/BRAKE (Telemetría)", style="Header.TLabel").grid(row=len(labels)+2, column=0, columnspan=4, pady=(5,5))
        
        # Etiquetas para ENABLE y DIR desde telemetría real
        enable_dir_labels = ["Pin ENABLE:", "Pin DIR:"]
        enable_dir_vars_lh = [self.telemetry_vars['enable_lh'], self.telemetry_vars['dir_lh']]
        enable_dir_vars_rh = [self.telemetry_vars['enable_rh'], self.telemetry_vars['dir_rh']]
        
        for i, label in enumerate(enable_dir_labels):
            ttk.Label(frame, text=label).grid(row=len(labels)+3+i, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=enable_dir_vars_lh[i]).grid(row=len(labels)+3+i, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=len(labels)+3+i, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=enable_dir_vars_rh[i]).grid(row=len(labels)+3+i, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+5, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de estados de pines integrada
        ttk.Label(frame, text="Estado Lógico de Pines (Comandos)", style="Header.TLabel").grid(row=len(labels)+6, column=0, columnspan=4, pady=(5,5))
        
        headers = ["Pin", "Motor LH", "Motor RH"]
        for i, header in enumerate(headers):
            ttk.Label(frame, text=header, font=font.Font(weight="bold")).grid(row=len(labels)+7, column=i, padx=5, pady=2)
        
        pins = ["SPEED", "DIR", "ENABLE"]
        for i, pin in enumerate(pins):
            ttk.Label(frame, text=pin).grid(row=len(labels)+8+i, column=0, padx=5, pady=2, sticky="w")
        
        for i, pin in enumerate(['speed_lh', 'dir_lh', 'enable_lh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=len(labels)+8+i, column=1, padx=5, pady=2)
        
        for i, pin in enumerate(['speed_rh', 'dir_rh', 'enable_rh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=len(labels)+8+i, column=2, padx=5, pady=2)
            
        # Separador para sección PID
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+12, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de información PID
        ttk.Label(frame, text="Información Control PID", style="Header.TLabel").grid(row=len(labels)+13, column=0, columnspan=4, pady=(5,5))
        
        pid_labels = ["PID Activo:", "Target:", "Feedback:", "Error:"]
        pid_vars_lh = [self.telemetry_vars['pid_enabled'], self.telemetry_vars['target_lh'], 
                       self.telemetry_vars['feedback_lh'], self.telemetry_vars['error_lh']]
        pid_vars_rh = [self.telemetry_vars['pid_enabled'], self.telemetry_vars['target_rh'],
                       self.telemetry_vars['feedback_rh'], self.telemetry_vars['error_rh']]
        
        for i, label in enumerate(pid_labels):
            ttk.Label(frame, text=label).grid(row=len(labels)+14+i, column=0, sticky="w", padx=5, pady=2)
            if i == 0:  # PID Activo se muestra solo una vez
                ttk.Label(frame, textvariable=pid_vars_lh[i]).grid(row=len(labels)+14+i, column=1, columnspan=3, sticky="w", padx=5, pady=2)
            else:
                ttk.Label(frame, textvariable=pid_vars_lh[i]).grid(row=len(labels)+14+i, column=1, sticky="e", padx=5, pady=2)
                ttk.Label(frame, text=label).grid(row=len(labels)+14+i, column=2, sticky="w", padx=20, pady=2)
                ttk.Label(frame, textvariable=pid_vars_rh[i]).grid(row=len(labels)+14+i, column=3, sticky="e", padx=5, pady=2)

        # --- Variables para sistema de rampa suave ---
        self.ramp_enabled = True  # Activar rampa suave por defecto
        self.ramp_step = 2  # Incrementos de 2 por paso de rampa (seg�n requerimiento)
        self.ramp_delay = 80  # 80ms entre pasos (suave pero responsivo)
        self.target_speed_lh = 0  # Velocidad objetivo LH
        self.target_speed_rh = 0  # Velocidad objetivo RH
        self.current_ramp_speed_lh = 0  # Velocidad actual en rampa LH
        self.current_ramp_speed_rh = 0  # Velocidad actual en rampa RH
        self.ramp_timer = None  # Timer para rampa
        self.is_ramping = False  # Flag para evitar rampas múltiples
        
        self.start_time = time.time()

        # --- Variables para control por teclado ---
        self.keyboard_control_enabled = tk.BooleanVar(value=True)
        self.keys_pressed = set()  # Conjunto de teclas actualmente presionadas
        
        # Limpiar cualquier estado previo problemático
        self.is_executing_buffer = False
        if hasattr(self, 'command_buffer'):
            self.command_buffer.clear()
        self.keyboard_speed = 100  # Velocidad base para control por teclado (restaurado a 100)
        self.is_moving = False  # Flag para evitar comandos duplicados
        
        # Variables para emular comportamiento de botones virtuales
        self.keyboard_repeat_timer = None  # Timer para repetición de teclas
        self.current_direction = None  # Dirección actual del movimiento
        self.is_reversing = False  # Flag para indicar si está en modo reversa

        # --- Variables para modo oscuro ---
        self.dark_mode = tk.BooleanVar(value=False)
        
        # --- Variables para modo de control ---
        self.control_mode = tk.StringVar(value="Lazo Abierto")  # "Lazo Abierto" o "Lazo Cerrado"
        self.open_loop_mode = True

        # --- Variables de Telemetría y Estado ---
        self.telemetry_vars = {
            'rpm_lh': tk.StringVar(value="N/A"), 'rpm_rh': tk.StringVar(value="N/A"),
            'kmh_lh': tk.StringVar(value="N/A"), 'kmh_rh': tk.StringVar(value="N/A"),
            'pulses_lh': tk.StringVar(value="N/A"), 'pulses_rh': tk.StringVar(value="N/A"),
            'speed_lh': tk.StringVar(value="N/A"), 'speed_rh': tk.StringVar(value="N/A"),
            # Variables PID
            'pid_enabled': tk.StringVar(value="No"), 'target_lh': tk.StringVar(value="N/A"),
            'target_rh': tk.StringVar(value="N/A"), 'feedback_lh': tk.StringVar(value="N/A"),
            'feedback_rh': tk.StringVar(value="N/A"), 'error_lh': tk.StringVar(value="N/A"),
            'error_rh': tk.StringVar(value="N/A"),
            # Variables de estado de pines ENABLE y DIR
            'enable_lh': tk.StringVar(value="� HIGH"), 'enable_rh': tk.StringVar(value="� HIGH"),
            'dir_lh': tk.StringVar(value="🟢 HIGH"), 'dir_rh': tk.StringVar(value="🟢 HIGH"),
            # Variable de Seguridad
            'safety_stop': tk.StringVar(value="No"),
            # Variable de Modo de Control
            'control_mode': tk.StringVar(value="Lazo Abierto"),
            # Backward compatibility for old references
            'stop_lh': tk.StringVar(value="🟢 HIGH"), 'stop_rh': tk.StringVar(value="🟢 HIGH"),
            'brake_lh': tk.StringVar(value="🟢 LOW"), 'brake_rh': tk.StringVar(value="🟢 LOW")
        }
        self.pin_states = {
            'speed_lh': tk.StringVar(value="0"), 'dir_lh': tk.StringVar(value="HIGH"),
            'enable_lh': tk.StringVar(value="HIGH"), 
            'speed_rh': tk.StringVar(value="0"), 'dir_rh': tk.StringVar(value="HIGH"),
            'enable_rh': tk.StringVar(value="HIGH"),
            # Backward compatibility aliases
            'pwm_lh': tk.StringVar(value="0"), 'pwm_rh': tk.StringVar(value="0"),
            'stop_lh': tk.StringVar(value="HIGH"), 'stop_rh': tk.StringVar(value="HIGH"),
            'brake_lh': tk.StringVar(value="LOW"), 'brake_rh': tk.StringVar(value="LOW")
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
        
        # Ejecutar diagnóstico USB automáticamente al iniciar
        self.diagnose_usb_connection()
        
        # --- Configurar control por teclado ---
        self.setup_keyboard_control()

    def create_connection_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Conexión USB Serial", padding="10")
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
        self.baud_rate_combobox.set('115200')  # USB Serial típicamente a 115200
        self.baud_rate_combobox.grid(row=1, column=1, sticky="ew", padx=5)

        self.refresh_button = ttk.Button(frame, text="Refrescar", command=self.refresh_ports)
        self.refresh_button.grid(row=1, column=2, sticky="ew", padx=5)

        self.connect_button = ttk.Button(frame, text="Conectar", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=3, sticky="ew")
        
        self.force_connect_button = ttk.Button(frame, text="Conectar Directo", command=self.force_connection)
        self.force_connect_button.grid(row=2, column=3, sticky="ew", pady=(2, 0))
        
        # Botón de test COM6
        self.test_com6_button = ttk.Button(frame, text="Test COM6", command=self.test_com6_connection)
        self.test_com6_button.grid(row=3, column=2, sticky="ew", pady=(2, 0))
        
        # Botón de diagnóstico USB
        self.diagnose_button = ttk.Button(frame, text="🔍 Diagnóstico USB", command=self.diagnose_usb_connection)
        self.diagnose_button.grid(row=3, column=3, sticky="ew", pady=(2, 0))

        self.connection_status = tk.StringVar(value="Estado: Desconectado")
        ttk.Label(frame, textvariable=self.connection_status, anchor="center").grid(row=4, column=0, columnspan=4, sticky="ew", pady=(5,0))

    def create_mode_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Modo", padding="10")
        frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # Modo de operación (Online/Offline)
        op_frame = ttk.Frame(frame)
        op_frame.pack(fill="x", pady=(0, 5))
        ttk.Radiobutton(op_frame, text="Offline", variable=self.operation_mode, value="Offline", command=self.update_ui_for_mode).pack(side="left", expand=True)
        ttk.Radiobutton(op_frame, text="Online", variable=self.operation_mode, value="Online", command=self.update_ui_for_mode).pack(side="left", expand=True)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo de Control (Lazo Abierto/Cerrado)
        control_frame = ttk.Frame(frame)
        control_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(control_frame, text="Control:", font=("Arial", 8, "bold")).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔓 Lazo Abierto", variable=self.control_mode, value="Lazo Abierto", command=self.change_control_mode).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔒 Lazo Cerrado (PID)", variable=self.control_mode, value="Lazo Cerrado", command=self.change_control_mode).pack(anchor="w")
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo oscuro
        ttk.Checkbutton(frame, text="🌙 Modo Oscuro", variable=self.dark_mode, command=self.toggle_dark_mode).pack(anchor="w")

    def create_control_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Controles del Robot", padding="10")
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        
        # Controles de avance con PWM variable
        forward_frame = ttk.Frame(frame)
        forward_frame.pack(fill="x", pady=2)
        ttk.Button(forward_frame, text="▲+\nAvanzar+", command=lambda: self.send_robot_command("FORWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(forward_frame, text="▲-\nAvanzar-", command=lambda: self.send_robot_command("FORWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar PWM actual de avance
        self.forward_speed_label = ttk.Label(frame, text=f"SPEED Avance: {self.forward_speed}")
        self.forward_speed_label.pack(fill="x", pady=2)
        
        turn_frame = ttk.Frame(frame)
        turn_frame.pack(fill="x", pady=2)
        ttk.Button(turn_frame, text="◄ Girar LH", command=lambda: self.send_robot_command("LEFT")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(turn_frame, text="Girar RH ►", command=lambda: self.send_robot_command("RIGHT")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        ttk.Button(frame, text="▼\nRetroceder", command=lambda: self.send_robot_command("BACKWARD")).pack(fill="x", pady=2)
        ttk.Button(frame, text="■\nPARADA", command=lambda: self.send_robot_command("STOP"), style="Stop.TButton").pack(fill="x", pady=(10, 2))
        
        settings_frame = ttk.LabelFrame(frame, text="Ajustes", padding="10")
        settings_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Label(settings_frame, text="Velocidad Giro/Reversa:").pack(fill="x")
        self.turn_speed_slider = ttk.Scale(settings_frame, from_=5, to=50, orient="horizontal")
        self.turn_speed_slider.set(12)  # Cambiar de 100 a 12
        self.turn_speed_slider.pack(fill="x", pady=(0, 10))
        
        ttk.Checkbutton(settings_frame, text="Invertir Dir. LH", variable=self.invert_dir_lh, command=lambda: self.send_inversion_command('L')).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Invertir Dir. RH", variable=self.invert_dir_rh, command=lambda: self.send_inversion_command('R')).pack(anchor="w")
        
        # --- Control PID ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control PID:", font=font.Font(weight="bold")).pack(anchor="w")
        
        pid_control_frame = ttk.Frame(settings_frame)
        pid_control_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(pid_control_frame, text="PID ON", command=self.enable_pid).pack(side="left", padx=(0,5))
        ttk.Button(pid_control_frame, text="PID OFF", command=self.disable_pid).pack(side="left", padx=5)
        
        # Target controls
        target_frame = ttk.Frame(settings_frame)
        target_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(target_frame, text="Target LH:").pack(side="left")
        self.target_lh_entry = ttk.Entry(target_frame, width=6)
        self.target_lh_entry.pack(side="left", padx=(5, 10))
        self.target_lh_entry.insert(0, "15.0")
        
        ttk.Label(target_frame, text="Target RH:").pack(side="left")
        self.target_rh_entry = ttk.Entry(target_frame, width=6)
        self.target_rh_entry.pack(side="left", padx=(5, 10))
        self.target_rh_entry.insert(0, "15.0")
        
        ttk.Button(target_frame, text="Set Target", command=self.set_pid_target).pack(side="left", padx=(5, 0))
        
        # PID tuning
        tune_frame = ttk.Frame(settings_frame)
        tune_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(tune_frame, text="Kp:").pack(side="left")
        self.kp_entry = ttk.Entry(tune_frame, width=6)
        self.kp_entry.pack(side="left", padx=(2, 5))
        self.kp_entry.insert(0, "0.15")
        
        ttk.Label(tune_frame, text="Ki:").pack(side="left")
        self.ki_entry = ttk.Entry(tune_frame, width=6)
        self.ki_entry.pack(side="left", padx=(2, 5))
        self.ki_entry.insert(0, "0.7")
        
        ttk.Label(tune_frame, text="Kd:").pack(side="left")
        self.kd_entry = ttk.Entry(tune_frame, width=6)
        self.kd_entry.pack(side="left", padx=(2, 5))
        self.kd_entry.insert(0, "0.001")
        
        ttk.Button(tune_frame, text="Tune", command=self.tune_pid).pack(side="left", padx=(5, 0))
        
        # --- Control Velocidad Analógica (Lazo Abierto) ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control Velocidad Analógica:", font=font.Font(weight="bold")).pack(anchor="w")
        
        analog_frame = ttk.Frame(settings_frame)
        analog_frame.pack(fill="x", pady=(5, 0))
        
        # Sliders para control independiente de cada motor
        ttk.Label(analog_frame, text="Motor LH (0-255):").pack(anchor="w")
        self.analog_lh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_lh_slider.pack(fill="x", pady=(0, 5))
        
        ttk.Label(analog_frame, text="Motor RH (0-255):").pack(anchor="w")
        self.analog_rh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_rh_slider.pack(fill="x", pady=(0, 5))
        
        # Botones de control rápido
        analog_buttons_frame = ttk.Frame(analog_frame)
        analog_buttons_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(analog_buttons_frame, text="Stop", command=self.analog_stop).pack(side="left", padx=(0, 5))
        ttk.Button(analog_buttons_frame, text="Sync", command=self.analog_sync).pack(side="left", padx=5)
        ttk.Button(analog_buttons_frame, text="Forward 128", command=self.analog_forward_half).pack(side="left", padx=5)
        
        # --- Control por teclado ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control por Teclado:", font=font.Font(weight="bold")).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Habilitar control por teclado", variable=self.keyboard_control_enabled).pack(anchor="w")
        
        # Etiquetas de ayuda para las teclas
        help_text = "↑: Avanzar+ | ↓: Avanzar-/Retroceder | ←→: Girar | Espacio: Parar"
        ttk.Label(settings_frame, text=help_text, font=("Segoe UI", 8), foreground="gray").pack(anchor="w", pady=(2, 0))
        
        # Estado del control por teclado
        self.keyboard_status_label = ttk.Label(settings_frame, text=f"SPEED: {self.forward_speed}", font=("Segoe UI", 8))
        self.keyboard_status_label.pack(anchor="w", pady=(2, 0))

    def create_telemetry_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Telemetría y Estados", padding="10")
        frame.grid(row=0, column=1, sticky="nsew")
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=1)
        
        # Sección de telemetría
        ttk.Label(frame, text="Motor Izquierdo (LH)", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0,5))
        ttk.Label(frame, text="Motor Derecho (RH)", style="Header.TLabel").grid(row=0, column=2, columnspan=2, pady=(0,5))
        
        # Etiquetas actualizadas con nuevos datos de Tacómetros
        labels = ["SPEED Actual:", "RPM:", "Velocidad (km/h):", "Pulsos Totales:", "Velocidad (m/s):"]
        vars_lh = [self.pin_states['speed_lh'], self.telemetry_vars['rpm_lh'], self.telemetry_vars['kmh_lh'], 
                   self.telemetry_vars['pulses_lh'], self.telemetry_vars['speed_lh']]
        vars_rh = [self.pin_states['speed_rh'], self.telemetry_vars['rpm_rh'], self.telemetry_vars['kmh_rh'],
                   self.telemetry_vars['pulses_rh'], self.telemetry_vars['speed_rh']]
        
        for i, label in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=i+1, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=vars_lh[i]).grid(row=i+1, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=i+1, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=vars_rh[i]).grid(row=i+1, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+1, column=0, columnspan=4, sticky="ew", pady=10)
        
        # **NUEVA SECCIÓN: Estado Real de Pines STOP/BRAKE desde Telemetría**
        ttk.Label(frame, text="Estado Real Pines STOP/BRAKE (Telemetría)", style="Header.TLabel").grid(row=len(labels)+2, column=0, columnspan=4, pady=(5,5))
        
        # Etiquetas para ENABLE y DIR desde telemetría real
        enable_dir_labels = ["Pin ENABLE:", "Pin DIR:"]
        enable_dir_vars_lh = [self.telemetry_vars['enable_lh'], self.telemetry_vars['dir_lh']]
        enable_dir_vars_rh = [self.telemetry_vars['enable_rh'], self.telemetry_vars['dir_rh']]
        
        for i, label in enumerate(enable_dir_labels):
            ttk.Label(frame, text=label).grid(row=len(labels)+3+i, column=0, sticky="w", padx=5, pady=2)
            ttk.Label(frame, textvariable=enable_dir_vars_lh[i]).grid(row=len(labels)+3+i, column=1, sticky="e", padx=5, pady=2)
            ttk.Label(frame, text=label).grid(row=len(labels)+3+i, column=2, sticky="w", padx=20, pady=2)
            ttk.Label(frame, textvariable=enable_dir_vars_rh[i]).grid(row=len(labels)+3+i, column=3, sticky="e", padx=5, pady=2)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+5, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de estados de pines integrada
        ttk.Label(frame, text="Estado Lógico de Pines (Comandos)", style="Header.TLabel").grid(row=len(labels)+6, column=0, columnspan=4, pady=(5,5))
        
        headers = ["Pin", "Motor LH", "Motor RH"]
        for i, header in enumerate(headers):
            ttk.Label(frame, text=header, font=font.Font(weight="bold")).grid(row=len(labels)+7, column=i, padx=5, pady=2)
        
        pins = ["SPEED", "DIR", "ENABLE"]
        for i, pin in enumerate(pins):
            ttk.Label(frame, text=pin).grid(row=len(labels)+8+i, column=0, padx=5, pady=2, sticky="w")
        
        for i, pin in enumerate(['speed_lh', 'dir_lh', 'enable_lh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=len(labels)+8+i, column=1, padx=5, pady=2)
        
        for i, pin in enumerate(['speed_rh', 'dir_rh', 'enable_rh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=len(labels)+8+i, column=2, padx=5, pady=2)
            
        # Separador para sección PID
        ttk.Separator(frame, orient='horizontal').grid(row=len(labels)+12, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Sección de información PID
        ttk.Label(frame, text="Información Control PID", style="Header.TLabel").grid(row=len(labels)+13, column=0, columnspan=4, pady=(5,5))
        
        pid_labels = ["PID Activo:", "Target:", "Feedback:", "Error:"]
        pid_vars_lh = [self.telemetry_vars['pid_enabled'], self.telemetry_vars['target_lh'], 
                       self.telemetry_vars['feedback_lh'], self.telemetry_vars['error_lh']]
        pid_vars_rh = [self.telemetry_vars['pid_enabled'], self.telemetry_vars['target_rh'],
                       self.telemetry_vars['feedback_rh'], self.telemetry_vars['error_rh']]
        
        for i, label in enumerate(pid_labels):
            ttk.Label(frame, text=label).grid(row=len(labels)+14+i, column=0, sticky="w", padx=5, pady=2)
            if i == 0:  # PID Activo se muestra solo una vez
                ttk.Label(frame, textvariable=pid_vars_lh[i]).grid(row=len(labels)+14+i, column=1, columnspan=3, sticky="w", padx=5, pady=2)
            else:
                ttk.Label(frame, textvariable=pid_vars_lh[i]).grid(row=len(labels)+14+i, column=1, sticky="e", padx=5, pady=2)
                ttk.Label(frame, text=label).grid(row=len(labels)+14+i, column=2, sticky="w", padx=20, pady=2)
                ttk.Label(frame, textvariable=pid_vars_rh[i]).grid(row=len(labels)+14+i, column=3, sticky="e", padx=5, pady=2)

        # --- Variables para sistema de rampa suave ---
        self.ramp_enabled = True  # Activar rampa suave por defecto
        self.ramp_step = 2  # Incrementos de 2 por paso de rampa (seg�n requerimiento)
        self.ramp_delay = 80  # 80ms entre pasos (suave pero responsivo)
        self.target_speed_lh = 0  # Velocidad objetivo LH
        self.target_speed_rh = 0  # Velocidad objetivo RH
        self.current_ramp_speed_lh = 0  # Velocidad actual en rampa LH
        self.current_ramp_speed_rh = 0  # Velocidad actual en rampa RH
        self.ramp_timer = None  # Timer para rampa
        self.is_ramping = False  # Flag para evitar rampas múltiples
        
        self.start_time = time.time()

        # --- Variables para control por teclado ---
        self.keyboard_control_enabled = tk.BooleanVar(value=True)
        self.keys_pressed = set()  # Conjunto de teclas actualmente presionadas
        
        # Limpiar cualquier estado previo problemático
        self.is_executing_buffer = False
        if hasattr(self, 'command_buffer'):
            self.command_buffer.clear()
        self.keyboard_speed = 100  # Velocidad base para control por teclado (restaurado a 100)
        self.is_moving = False  # Flag para evitar comandos duplicados
        
        # Variables para emular comportamiento de botones virtuales
        self.keyboard_repeat_timer = None  # Timer para repetición de teclas
        self.current_direction = None  # Dirección actual del movimiento
        self.is_reversing = False  # Flag para indicar si está en modo reversa

        # --- Variables para modo oscuro ---
        self.dark_mode = tk.BooleanVar(value=False)
        
        # --- Variables para modo de control ---
        self.control_mode = tk.StringVar(value="Lazo Abierto")  # "Lazo Abierto" o "Lazo Cerrado"
        self.open_loop_mode = True

        # --- Variables de Telemetría y Estado ---
        self.telemetry_vars = {
            'rpm_lh': tk.StringVar(value="N/A"), 'rpm_rh': tk.StringVar(value="N/A"),
            'kmh_lh': tk.StringVar(value="N/A"), 'kmh_rh': tk.StringVar(value="N/A"),
            'pulses_lh': tk.StringVar(value="N/A"), 'pulses_rh': tk.StringVar(value="N/A"),
            'speed_lh': tk.StringVar(value="N/A"), 'speed_rh': tk.StringVar(value="N/A"),
            # Variables PID
            'pid_enabled': tk.StringVar(value="No"), 'target_lh': tk.StringVar(value="N/A"),
            'target_rh': tk.StringVar(value="N/A"), 'feedback_lh': tk.StringVar(value="N/A"),
            'feedback_rh': tk.StringVar(value="N/A"), 'error_lh': tk.StringVar(value="N/A"),
            'error_rh': tk.StringVar(value="N/A"),
            # Variables de estado de pines ENABLE y DIR
            'enable_lh': tk.StringVar(value="� HIGH"), 'enable_rh': tk.StringVar(value="� HIGH"),
            'dir_lh': tk.StringVar(value="🟢 HIGH"), 'dir_rh': tk.StringVar(value="🟢 HIGH"),
            # Variable de Seguridad
            'safety_stop': tk.StringVar(value="No"),
            # Variable de Modo de Control
            'control_mode': tk.StringVar(value="Lazo Abierto"),
            # Backward compatibility for old references
            'stop_lh': tk.StringVar(value="🟢 HIGH"), 'stop_rh': tk.StringVar(value="🟢 HIGH"),
            'brake_lh': tk.StringVar(value="🟢 LOW"), 'brake_rh': tk.StringVar(value="🟢 LOW")
        }
        self.pin_states = {
            'speed_lh': tk.StringVar(value="0"), 'dir_lh': tk.StringVar(value="HIGH"),
            'enable_lh': tk.StringVar(value="HIGH"), 
            'speed_rh': tk.StringVar(value="0"), 'dir_rh': tk.StringVar(value="HIGH"),
            'enable_rh': tk.StringVar(value="HIGH"),
            # Backward compatibility aliases
            'pwm_lh': tk.StringVar(value="0"), 'pwm_rh': tk.StringVar(value="0"),
            'stop_lh': tk.StringVar(value="HIGH"), 'stop_rh': tk.StringVar(value="HIGH"),
            'brake_lh': tk.StringVar(value="LOW"), 'brake_rh': tk.StringVar(value="LOW")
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
        
        # Ejecutar diagnóstico USB automáticamente al iniciar
        self.diagnose_usb_connection()
        
        # --- Configurar control por teclado ---
        self.setup_keyboard_control()

    def create_connection_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Conexión USB Serial", padding="10")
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
        self.baud_rate_combobox.set('115200')  # USB Serial típicamente a 115200
        self.baud_rate_combobox.grid(row=1, column=1, sticky="ew", padx=5)

        self.refresh_button = ttk.Button(frame, text="Refrescar", command=self.refresh_ports)
        self.refresh_button.grid(row=1, column=2, sticky="ew", padx=5)

        self.connect_button = ttk.Button(frame, text="Conectar", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=3, sticky="ew")
        
        self.force_connect_button = ttk.Button(frame, text="Conectar Directo", command=self.force_connection)
        self.force_connect_button.grid(row=2, column=3, sticky="ew", pady=(2, 0))
        
        # Botón de test COM6
        self.test_com6_button = ttk.Button(frame, text="Test COM6", command=self.test_com6_connection)
        self.test_com6_button.grid(row=3, column=2, sticky="ew", pady=(2, 0))
        
        # Botón de diagnóstico USB
        self.diagnose_button = ttk.Button(frame, text="🔍 Diagnóstico USB", command=self.diagnose_usb_connection)
        self.diagnose_button.grid(row=3, column=3, sticky="ew", pady=(2, 0))

        self.connection_status = tk.StringVar(value="Estado: Desconectado")
        ttk.Label(frame, textvariable=self.connection_status, anchor="center").grid(row=4, column=0, columnspan=4, sticky="ew", pady=(5,0))

    def create_mode_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Modo", padding="10")
        frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # Modo de operación (Online/Offline)
        op_frame = ttk.Frame(frame)
        op_frame.pack(fill="x", pady=(0, 5))
        ttk.Radiobutton(op_frame, text="Offline", variable=self.operation_mode, value="Offline", command=self.update_ui_for_mode).pack(side="left", expand=True)
        ttk.Radiobutton(op_frame, text="Online", variable=self.operation_mode, value="Online", command=self.update_ui_for_mode).pack(side="left", expand=True)
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo de Control (Lazo Abierto/Cerrado)
        control_frame = ttk.Frame(frame)
        control_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(control_frame, text="Control:", font=("Arial", 8, "bold")).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔓 Lazo Abierto", variable=self.control_mode, value="Lazo Abierto", command=self.change_control_mode).pack(anchor="w")
        ttk.Radiobutton(control_frame, text="🔒 Lazo Cerrado (PID)", variable=self.control_mode, value="Lazo Cerrado", command=self.change_control_mode).pack(anchor="w")
        
        # Separador
        ttk.Separator(frame, orient='horizontal').pack(fill="x", pady=5)
        
        # Modo oscuro
        ttk.Checkbutton(frame, text="🌙 Modo Oscuro", variable=self.dark_mode, command=self.toggle_dark_mode).pack(anchor="w")

    def create_control_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Controles del Robot", padding="10")
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        
        # Controles de avance con PWM variable
        forward_frame = ttk.Frame(frame)
        forward_frame.pack(fill="x", pady=2)
        ttk.Button(forward_frame, text="▲+\nAvanzar+", command=lambda: self.send_robot_command("FORWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(forward_frame, text="▲-\nAvanzar-", command=lambda: self.send_robot_command("FORWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar PWM actual de avance
        self.forward_speed_label = ttk.Label(frame, text=f"SPEED Avance: {self.forward_speed}")
        self.forward_speed_label.pack(fill="x", pady=2)
        
        turn_frame = ttk.Frame(frame)
        turn_frame.pack(fill="x", pady=2)
        ttk.Button(turn_frame, text="◄ Girar LH", command=lambda: self.send_robot_command("LEFT")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(turn_frame, text="Girar RH ►", command=lambda: self.send_robot_command("RIGHT")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        ttk.Button(frame, text="▼\nRetroceder", command=lambda: self.send_robot_command("BACKWARD")).pack(fill="x", pady=2)
        ttk.Button(frame, text="■\nPARADA", command=lambda: self.send_robot_command("STOP"), style="Stop.TButton").pack(fill="x", pady=(10, 2))
        
        settings_frame = ttk.LabelFrame(frame, text="Ajustes", padding="10")
        settings_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Label(settings_frame, text="Velocidad Giro/Reversa:").pack(fill="x")
        self.turn_speed_slider = ttk.Scale(settings_frame, from_=5, to=50, orient="horizontal")
        self.turn_speed_slider.set(12)  # Cambiar de 100 a 12
        self.turn_speed_slider.pack(fill="x", pady=(0, 10))
        
        ttk.Checkbutton(settings_frame, text="Invertir Dir. LH", variable=self.invert_dir_lh, command=lambda: self.send_inversion_command('L')).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Invertir Dir. RH", variable=self.invert_dir_rh, command=lambda: self.send_inversion_command('R')).pack(anchor="w")
        
        # --- Control PID ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control PID:", font=font.Font(weight="bold")).pack(anchor="w")
        
        pid_control_frame = ttk.Frame(settings_frame)
        pid_control_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(pid_control_frame, text="PID ON", command=self.enable_pid).pack(side="left", padx=(0,5))
        ttk.Button(pid_control_frame, text="PID OFF", command=self.disable_pid).pack(side="left", padx=5)
        
        # Target controls
        target_frame = ttk.Frame(settings_frame)
        target_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(target_frame, text="Target LH:").pack(side="left")
        self.target_lh_entry = ttk.Entry(target_frame, width=6)
        self.target_lh_entry.pack(side="left", padx=(5, 10))
        self.target_lh_entry.insert(0, "15.0")
        
        ttk.Label(target_frame, text="Target RH:").pack(side="left")
        self.target_rh_entry = ttk.Entry(target_frame, width=6)
        self.target_rh_entry.pack(side="left", padx=(5, 10))
        self.target_rh_entry.insert(0, "15.0")
        
        ttk.Button(target_frame, text="Set Target", command=self.set_pid_target).pack(side="left", padx=(5, 0))
        
        # PID tuning
        tune_frame = ttk.Frame(settings_frame)
        tune_frame.pack(fill="x", pady=(5, 0))
        ttk.Label(tune_frame, text="Kp:").pack(side="left")
        self.kp_entry = ttk.Entry(tune_frame, width=6)
        self.kp_entry.pack(side="left", padx=(2, 5))
        self.kp_entry.insert(0, "0.15")
        
        ttk.Label(tune_frame, text="Ki:").pack(side="left")
        self.ki_entry = ttk.Entry(tune_frame, width=6)
        self.ki_entry.pack(side="left", padx=(2, 5))
        self.ki_entry.insert(0, "0.7")
        
        ttk.Label(tune_frame, text="Kd:").pack(side="left")
        self.kd_entry = ttk.Entry(tune_frame, width=6)
        self.kd_entry.pack(side="left", padx=(2, 5))
        self.kd_entry.insert(0, "0.001")
        
        ttk.Button(tune_frame, text="Tune", command=self.tune_pid).pack(side="left", padx=(5, 0))
        
        # --- Control Velocidad Analógica (Lazo Abierto) ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control Velocidad Analógica:", font=font.Font(weight="bold")).pack(anchor="w")
        
        analog_frame = ttk.Frame(settings_frame)
        analog_frame.pack(fill="x", pady=(5, 0))
        
        # Sliders para control independiente de cada motor
        ttk.Label(analog_frame, text="Motor LH (0-255):").pack(anchor="w")
        self.analog_lh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_lh_slider.pack(fill="x", pady=(0, 5))
        
        ttk.Label(analog_frame, text="Motor RH (0-255):").pack(anchor="w")
        self.analog_rh_slider = ttk.Scale(analog_frame, from_=0, to=255, orient="horizontal", command=self.update_analog_speed)
        self.analog_rh_slider.pack(fill="x", pady=(0, 5))
        
        # Botones de control rápido
        analog_buttons_frame = ttk.Frame(analog_frame)
        analog_buttons_frame.pack(fill="x", pady=(5, 0))
        ttk.Button(analog_buttons_frame, text="Stop", command=self.analog_stop).pack(side="left", padx=(0, 5))
        ttk.Button(analog_buttons_frame, text="Sync", command=self.analog_sync).pack(side="left", padx=5)
        ttk.Button(analog_buttons_frame, text="Forward 128", command=self.analog_forward_half).pack(side="left", padx=5)
        
        # --- Control por teclado ---
        ttk.Separator(settings_frame, orient='horizontal').pack(fill="x", pady=(10, 5))
        ttk.Label(settings_frame, text="Control por Teclado:", font=font.Font(weight="bold")).pack(anchor="w")
        ttk.Checkbutton(settings_frame, text="Habilitar control por teclado", variable=self.keyboard_control_enabled).pack(anchor="w")
        
        # Etiquetas de ayuda para las teclas
        help_text = "↑: Avanzar+ | ↓: Avanzar-/Retroceder | ←→: Girar | Espacio: Parar"
        ttk.Label(settings_frame, text=help_text, font=("Segoe UI", 8), foreground="gray").pack(anchor="w", pady=(2, 0))
        
        # Estado del control por teclado
        self.keyboard_status_label = ttk.Label(settings_frame, text=f"SPEED: {self.forward_speed}", font=("Segoe UI", 8))
        self.keyboard_status_label.pack(anchor="w", pady=(2, 0))

    def start_smooth_ramp(self, target_lh, target_rh, command_type="FORWARD"):
        """Iniciar rampa suave hacia velocidades objetivo manteniendo incrementos de 2"""
        if not self.ramp_enabled:
            # Si rampa está desactivada, cambio directo
            self.send_direct_speed_command(target_lh, target_rh, command_type)
            return
            
        # Cancelar rampa anterior si existe
        if self.ramp_timer:
            self.root.after_cancel(self.ramp_timer)
            self.ramp_timer = None
            
        self.target_speed_lh = target_lh
        self.target_speed_rh = target_rh
        self.command_type = command_type
        self.is_ramping = True
        
        print(f"[RAMPA SUAVE] Iniciando transición: LH {self.current_ramp_speed_lh}→{target_lh}, RH {self.current_ramp_speed_rh}→{target_rh}")
        
        # Iniciar el proceso de rampa
        self.execute_ramp_step()
    
    def execute_ramp_step(self):
        """Ejecutar un paso de la rampa suave con incrementos de 3"""
        if not self.is_ramping:
            return
            
        # Calcular siguiente paso para LH
        if self.current_ramp_speed_lh < self.target_speed_lh:
            self.current_ramp_speed_lh = min(self.target_speed_lh, self.current_ramp_speed_lh + self.ramp_step)
        elif self.current_ramp_speed_lh > self.target_speed_lh:
            self.current_ramp_speed_lh = max(self.target_speed_lh, self.current_ramp_speed_lh - self.ramp_step)
            
        # Calcular siguiente paso para RH
        if self.current_ramp_speed_rh < self.target_speed_rh:
            self.current_ramp_speed_rh = min(self.target_speed_rh, self.current_ramp_speed_rh + self.ramp_step)
        elif self.current_ramp_speed_rh > self.target_speed_rh:
            self.current_ramp_speed_rh = max(self.target_speed_rh, self.current_ramp_speed_rh - self.ramp_step)
        
        # Enviar comando con velocidades actuales de rampa
        self.send_direct_speed_command(self.current_ramp_speed_lh, self.current_ramp_speed_rh, self.command_type)
        
        # Verificar si llegó al objetivo
        if self.current_ramp_speed_lh == self.target_speed_lh and self.current_ramp_speed_rh == self.target_speed_rh:
            print(f"[RAMPA SUAVE] Transición completada: LH={self.current_ramp_speed_lh}, RH={self.current_ramp_speed_rh}")
            self.is_ramping = False
            return
        
        # Programar siguiente paso
        self.ramp_timer = self.root.after(self.ramp_delay, self.execute_ramp_step)
    
    def send_direct_speed_command(self, speed_lh, speed_rh, command_type):
        """Enviar comando directo sin rampa adicional"""
        if not self.is_connected:
            return
            
        try:
            if command_type == "FORWARD":
                # Para FORWARD, usar la velocidad actual de forward_speed pero aplicar rampa
                effective_speed = max(speed_lh, speed_rh)
                full_command = f"FORWARD,{effective_speed}\n"
            elif command_type == "BACKWARD":
                effective_speed = max(speed_lh, speed_rh)
                full_command = f"BACKWARD,{effective_speed}\n"
            elif command_type == "LEFT":
                full_command = f"LEFT,{speed_rh}\n"  # Solo rueda derecha se mueve
            elif command_type == "RIGHT":
                full_command = f"RIGHT,{speed_lh}\n"  # Solo rueda izquierda se mueve
            elif command_type == "STOP":
                full_command = "STOP\n"
            else:
                return
                
            self.send_to_arduino(full_command.encode('utf-8'))
            
            # Actualizar interfaz con velocidades de rampa actuales
            self.pin_states['pwm_lh'].set(str(speed_lh))
            self.pin_states['pwm_rh'].set(str(speed_rh))
            self.pin_states['speed_lh'].set(str(speed_lh))
            self.pin_states['speed_rh'].set(str(speed_rh))
            
        except Exception as e:
            print(f"[ERROR] send_direct_speed_command: {e}")
    
    def stop_smooth_ramp(self):
        """Detener rampa suave inmediatamente hacia parada"""
        if self.ramp_timer:
            self.root.after_cancel(self.ramp_timer)
            self.ramp_timer = None
        
        # Rampa hacia parada suave
        self.start_smooth_ramp(0, 0, "STOP")

    def send_robot_command(self, command):
        """Función principal para enviar comandos de robot con rampa suave"""
        speed = int(self.turn_speed_slider.get()) if hasattr(self, 'turn_speed_slider') else 30
        
        # Manejar comandos de SPEED variable para avanzar con incrementos de 2
        if command == "FORWARD+":
            self.forward_speed = min(255, self.forward_speed + 2)  # Incrementar de 2 en 2
            # Garantizar que la velocidad inicial nunca sea mayor de 5
            if self.forward_speed <= 5:
                self.forward_speed = min(5, self.forward_speed)
            self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
            # Usar rampa suave para transición
            self.start_smooth_ramp(self.forward_speed, self.forward_speed, "FORWARD")
            return
        elif command == "FORWARD-":
            self.forward_speed = max(0, self.forward_speed - 2)  # Decrementar de 2 en 2
            self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
            # Usar rampa suave para transición
            if self.forward_speed > 0:
                self.start_smooth_ramp(self.forward_speed, self.forward_speed, "FORWARD")
            else:
                self.start_smooth_ramp(0, 0, "STOP")
            return
        elif command == "FORWARD":
            # Comando directo de avance
            self.start_smooth_ramp(self.forward_speed, self.forward_speed, "FORWARD")
            return
        elif command == "BACKWARD":
            # Movimiento hacia atrás con velocidad actual
            self.start_smooth_ramp(self.forward_speed, self.forward_speed, "BACKWARD")
            return
        elif command == "LEFT":
            # Giro a la izquierda
            self.start_smooth_ramp(0, speed, "LEFT")
            return
        elif command == "RIGHT":
            # Giro a la derecha
            self.start_smooth_ramp(speed, 0, "RIGHT")
            return
        elif command == "STOP":
            # Parada suave
            self.start_smooth_ramp(0, 0, "STOP")
            return
    
    def send_to_arduino(self, data):
        """Enviar datos al Arduino por puerto serial"""
        if not self.is_connected or not self.serial_port:
            return
        try:
            self.serial_port.write(data)
            print(f"[COMANDO] Enviado: {data.decode('utf-8', errors='ignore').strip()}")
        except Exception as e:
            print(f"[ERROR] send_to_arduino: {e}")

    def setup_styles(self):
        """Configurar estilos de la interfaz"""
        self.style.configure("TLabel", font=("Segoe UI", 10))
        self.style.configure("TButton", font=("Segoe UI", 10))
        self.style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"))
        self.style.configure("Header.TLabel", font=("Segoe UI", 12, "bold"))
        self.style.configure("Stop.TButton", foreground="red", font=("Segoe UI", 10, "bold"))

    def setup_keyboard_control(self):
        """Configurar control por teclado"""
        # Por el momento, función vacía - se puede implementar más tarde
        # La funcionalidad de teclado puede agregarse según se necesite
        pass

    def create_telemetry_graphs(self, parent):
        """Crear gráficos de telemetría"""
        # Función simplificada por el momento
        graphs_frame = ttk.LabelFrame(parent, text="Gráficos de Telemetría", padding="10")
        graphs_frame.pack(fill="both", expand=True, pady=(10, 0))
        
        # Placeholder para gráficos
        ttk.Label(graphs_frame, text="Gráficos de telemetría disponibles cuando esté conectado", 
                 style="Header.TLabel").pack(pady=20)

    def update_ui_for_mode(self):
        """Actualizar interfaz según el modo de operación"""
        is_offline = self.operation_mode.get() == "Offline" if hasattr(self, 'operation_mode') else True
        
        # Actualizar variables de telemetría
        for var in self.telemetry_vars.values():
            var.set("N/A" if is_offline else "0.00")
            
        # Si está offline y conectado, desconectar
        if is_offline and self.is_connected:
            try:
                self.is_connected = False
                if hasattr(self, 'serial_port') and self.serial_port:
                    self.serial_port.close()
            except:
                pass
        
        # Actualizar estado de botones si existen
        try:
            new_state = "disabled" if is_offline else "normal"
            combo_state = "disabled" if is_offline else "readonly"
            
            if hasattr(self, 'connect_button'):
                self.connect_button.config(state=new_state)
            if hasattr(self, 'force_connect_button'):
                self.force_connect_button.config(state=new_state)
            if hasattr(self, 'refresh_button'):
                self.refresh_button.config(state=new_state)
            if hasattr(self, 'port_combobox'):
                self.port_combobox.config(state=combo_state)
            if hasattr(self, 'baud_rate_combobox'):
                self.baud_rate_combobox.config(state=combo_state)
        except:
            pass

    def refresh_ports(self):
        """Refrescar lista de puertos serie disponibles"""
        try:
            ports = [port.device for port in serial.tools.list_ports.comports()]
            if hasattr(self, 'port_combobox'):
                self.port_combobox['values'] = ports
                if ports and not self.port_combobox.get():
                    # Preferir COM6 si está disponible
                    if 'COM6' in ports:
                        self.port_combobox.set('COM6')
                    else:
                        self.port_combobox.set(ports[0])
        except Exception as e:
            print(f"[ERROR] refresh_ports: {e}")

    def diagnose_usb_connection(self):
        """Diagnóstico básico de conexión USB"""
        try:
            ports = [port.device for port in serial.tools.list_ports.comports()]
            print(f"[DIAGNÓSTICO] Puertos disponibles: {ports}")
            if 'COM6' in ports:
                print("[DIAGNÓSTICO] COM6 disponible - recomendado para HC-05")
            else:
                print("[DIAGNÓSTICO] COM6 no disponible - verificar conexión HC-05")
        except Exception as e:
            print(f"[ERROR] diagnose_usb_connection: {e}")

    def analog_forward_half(self):
        """Avanzar con velocidad media (128)"""
        self.forward_speed = 128
        self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
        self.start_smooth_ramp(128, 128, "FORWARD")

    def toggle_connection(self):
        """Alternar conexión serie"""
        if self.is_connected:
            self.disconnect()
            return
        
        port = self.port_combobox.get() if hasattr(self, 'port_combobox') else 'COM6'
        baud_rate = self.baud_rate_combobox.get() if hasattr(self, 'baud_rate_combobox') else '9600'
        
        if not port or not baud_rate:
            if hasattr(self, 'connection_status'):
                self.connection_status.set("Estado: Seleccione puerto y velocidad")
            return

        try:
            if hasattr(self, 'connection_status'):
                self.connection_status.set(f"Estado: Conectando a {port} @ {baud_rate}...")
            self.root.update_idletasks()
            print(f"Intentando conectar a {port} a {baud_rate} baudios...")

            import serial
            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3)
            
            # Test connection with PING
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            
            success = False
            for attempt in range(3):
                print(f"Intento {attempt + 1}: Enviando PING...")
                self.serial_port.write(b"PING\n")
                time.sleep(0.2)
                
                for _ in range(5):
                    if self.serial_port.in_waiting > 0:
                        response = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                        print(f"Respuesta recibida: '{response}'")
                        
                        if response == "READY":
                            success = True
                            break
                        elif response.startswith("DATA,"):
                            print("Recibiendo datos de telemetría - Arduino funcionando")
                            continue
                    time.sleep(0.1)
                
                if success:
                    break
                
                self.serial_port.flushInput()
                time.sleep(0.5)

            if success:
                self.is_connected = True
                if hasattr(self, 'connect_button'):
                    self.connect_button.config(text="Desconectar")
                if hasattr(self, 'connection_status'):
                    self.connection_status.set(f"Estado: Conectado a {port}")
                print(f"Éxito: Conectado a {port}")
                
                # Iniciar hilo de lectura si no existe
                if not hasattr(self, 'reading_thread') or not self.reading_thread or not self.reading_thread.is_alive():
                    self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                    self.reading_thread.start()
            else:
                if hasattr(self, 'connection_status'):
                    self.connection_status.set(f"Estado: Sin respuesta READY de {port}")
                print(f"Fallo: No se recibió READY después de 3 intentos")
                self.serial_port.close()

        except Exception as e:
            error_msg = str(e)
            if "Access is denied" in error_msg:
                error_msg = f"Acceso denegado a {port}. ¿Otro programa lo usa?"
            
            if hasattr(self, 'connection_status'):
                self.connection_status.set(f"Estado: {error_msg}")
            print(f"Error al conectar a {port}: {e}")
            if hasattr(self, 'serial_port') and self.serial_port and hasattr(self.serial_port, 'is_open') and self.serial_port.is_open:
                self.serial_port.close()

    def disconnect(self):
        """Desconectar del puerto serie"""
        try:
            if self.is_connected and hasattr(self, 'serial_port') and self.serial_port:
                self.serial_port.close()
            self.is_connected = False
            if hasattr(self, 'connect_button'):
                self.connect_button.config(text="Conectar")
            if hasattr(self, 'connection_status'):
                self.connection_status.set("Estado: Desconectado")
            print("Desconectado.")
        except Exception as e:
            print(f"Error al desconectar: {e}")

    def force_connection(self):
        """Conectar directamente sin verificar PING"""
        if self.is_connected:
            self.disconnect()
            return
        
        port = self.port_combobox.get() if hasattr(self, 'port_combobox') else 'COM6'
        baud_rate = self.baud_rate_combobox.get() if hasattr(self, 'baud_rate_combobox') else '9600'
        
        if not port or not baud_rate:
            if hasattr(self, 'connection_status'):
                self.connection_status.set("Estado: Seleccione puerto y velocidad")
            return

        try:
            if hasattr(self, 'connection_status'):
                self.connection_status.set(f"Estado: Conectando forzado a {port} @ {baud_rate}...")
            self.root.update_idletasks()
            print(f"Conectando forzado a {port} a {baud_rate} baudios...")

            import serial
            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3)
            
            # Conexión directa sin verificación PING
            self.is_connected = True
            if hasattr(self, 'connect_button'):
                self.connect_button.config(text="Desconectar")
            if hasattr(self, 'connection_status'):
                self.connection_status.set(f"Estado: Conectado forzado a {port}")
            print(f"Éxito: Conectado forzado a {port}")
            
            # Iniciar hilo de lectura
            if not hasattr(self, 'reading_thread') or not self.reading_thread or not self.reading_thread.is_alive():
                self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                self.reading_thread.start()

        except Exception as e:
            error_msg = str(e)
            if "Access is denied" in error_msg:
                error_msg = f"Acceso denegado a {port}. ¿Otro programa lo usa?"
            
            if hasattr(self, 'connection_status'):
                self.connection_status.set(f"Estado: {error_msg}")
            print(f"Error al conectar forzado a {port}: {e}")

    def test_com6_connection(self):
        """Test específico para COM6"""
        if hasattr(self, 'port_combobox'):
            self.port_combobox.set('COM6')
        if hasattr(self, 'baud_rate_combobox'):
            self.baud_rate_combobox.set('9600')
        self.toggle_connection()

    def change_control_mode(self):
        """Cambiar modo de control (Lazo Abierto/Lazo Cerrado)"""
        mode = self.control_mode.get() if hasattr(self, 'control_mode') else "Lazo Abierto"
        self.open_loop_mode = (mode == "Lazo Abierto")
        print(f"[MODO CONTROL] Cambiado a: {mode}")

    def read_serial_data(self):
        """Leer datos del puerto serie"""
        while self.is_connected:
            try:
                if hasattr(self, 'serial_port') and self.serial_port and self.serial_port.in_waiting:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("DATA,"):
                        # Procesar datos de telemetría
                        parts = line.split(',')
                        if len(parts) >= 4:
                            print(f"[TELEMETRÍA] {line}")
                            # Aquí se pueden procesar los datos según el formato
                            
                time.sleep(0.01)  # Pequeña pausa para no saturar el CPU
            except Exception as e:
                print(f"Error leyendo datos serie: {e}")
                break

    def clear_command_buffer(self):
        """Limpiar buffer de comandos si existe"""
        if hasattr(self, 'command_buffer'):
            self.command_buffer.clear()
        if hasattr(self, 'buffer_timer') and self.buffer_timer:
            try:
                self.root.after_cancel(self.buffer_timer)
                self.buffer_timer = None
            except:
                pass

    def on_closing(self):
        print("[CLEANUP] Iniciando proceso de cierre limpio...")
        
        # Limpiar todo al cerrar
        self.keys_pressed.clear()
        self.clear_command_buffer()
        
        # Cancelar timer de teclado si está activo
        if hasattr(self, 'keyboard_repeat_timer') and self.keyboard_repeat_timer:
            self.root.after_cancel(self.keyboard_repeat_timer)
            
        # Parar el robot y desconectar
        if self.is_connected:
            try:
                self.send_robot_command("STOP")
                time.sleep(0.2)
                print("[CLEANUP] Robot detenido")
            except:
                pass
            self.disconnect()
        
        # Cerrar puerto serie si está abierto
        if hasattr(self, 'serial_port') and self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.close()
                print("[CLEANUP] Puerto serie cerrado")
            except:
                pass
        
        # Terminar thread de lectura si está activo
        if hasattr(self, 'reading_thread') and self.reading_thread and self.reading_thread.is_alive():
            try:
                # Dar tiempo para que termine el thread
                self.reading_thread.join(timeout=1.0)
                print("[CLEANUP] Thread de lectura terminado")
            except:
                pass
        
        # Cancelar cualquier timer pendiente
        if hasattr(self, 'buffer_timer') and self.buffer_timer:
            try:
                self.root.after_cancel(self.buffer_timer)
                print("[CLEANUP] Timer de buffer cancelado")
            except:
                pass
        
        print("[CLEANUP] Proceso de cierre completado")
        self.root.destroy()
        
        # Forzar salida limpia del programa
        import sys
        sys.exit(0)

if __name__ == "__main__":
    root = tk.Tk()
    app = MotorControlGUI(root)
    root.mainloop()
