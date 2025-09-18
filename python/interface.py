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
        self.operation_mode = tk.StringVar(value="Offline")
        self.wheel_diameter_cm = 22.0
        
        # --- Variable para controlar SPEED de avance ---
        self.forward_speed = 0  # SPEED inicial - empieza en 0 (incrementos de 0.05)
        
        # --- Variable para controlar SPEED de retroceso ---
        self.backward_speed = 0  # SPEED inicial - empieza en 0 (incrementos de 0.05)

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
        self.pwm_lh_data = deque(maxlen=self.max_data_points)
        self.pwm_rh_data = deque(maxlen=self.max_data_points)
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
        
        # --- Threading lock para datos compartidos ---
        self.data_lock = threading.Lock()
        
        self.start_time = time.time()

        # --- Variables para control por teclado ---
        self.keyboard_control_enabled = tk.BooleanVar(value=True)
        self.keys_pressed = set()  # Conjunto de teclas actualmente presionadas
        
        # Limpiar cualquier estado previo problemático
        self.is_executing_buffer = False
        if hasattr(self, 'command_buffer'):
            self.command_buffer.clear()
        self.keyboard_speed = 100  # Velocidad base para control por teclado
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
        
        # --- Crear la interfaz ---
        self.create_interface()

    def safe_int(self, value, default=0):
        """Convierte seguramente un valor a int"""
        try:
            if value == '' or value is None:
                return default
            return int(float(value))  # Convertir primero a float para manejar "0.00"
        except (ValueError, TypeError):
            return default
    
    def safe_float(self, value, default=0.0):
        """Convierte seguramente un valor a float"""
        try:
            if value == '' or value is None:
                return default
            return float(value)
        except (ValueError, TypeError):
            return default

    def setup_styles(self):
        """Configura los estilos de la interfaz"""
        pass  # Los estilos se configuran individualmente en cada widget

    def create_interface(self):
        """Crea todos los widgets de la interfaz"""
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
        self.baud_rate_combobox = ttk.Combobox(frame, values=['9600', '38400', '57600', '115200', '230400', '500000'], state="readonly")
        self.baud_rate_combobox.set('38400')  # Por defecto 38400 baudios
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
        
        # Botón de conexión Bluetooth optimizada
        self.bt_connect_button = ttk.Button(frame, text="🔵 BT Connect", command=self.bluetooth_connection)
        self.bt_connect_button.grid(row=4, column=2, sticky="ew", pady=(2, 0))
        
        # Botón de Emergency Stop para recuperar control
        self.emergency_button = ttk.Button(frame, text="🚨 Emergency", command=self.emergency_disconnect)
        self.emergency_button.grid(row=5, column=2, sticky="ew", pady=(2, 0))
        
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
        
        # Controles de retroceso con PWM variable
        backward_frame = ttk.Frame(frame)
        backward_frame.pack(fill="x", pady=2)
        ttk.Button(backward_frame, text="▼+\nRetroceder+", command=lambda: self.send_robot_command("BACKWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(backward_frame, text="▼-\nRetroceder-", command=lambda: self.send_robot_command("BACKWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar velocidad actual de retroceso (incrementos de 2)
        self.backward_speed_label = ttk.Label(frame, text=f"SPEED Retroceso: {self.backward_speed}")
        self.backward_speed_label.pack(fill="x", pady=2)
        
        ttk.Button(frame, text="■\nPARADA", command=lambda: self.send_robot_command("STOP"), style="Stop.TButton").pack(fill="x", pady=(10, 2))
        
        settings_frame = ttk.LabelFrame(frame, text="Ajustes", padding="10")
        settings_frame.pack(fill="x", pady=(15, 0))
        
        ttk.Label(settings_frame, text="Velocidad Giro/Reversa:").pack(fill="x")
        self.turn_speed_slider = ttk.Scale(settings_frame, from_=50, to=200, orient="horizontal")
        self.turn_speed_slider.set(100)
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
        
        try:
            # Configurar matplotlib para usar un backend compatible
            import matplotlib
            matplotlib.use('TkAgg')  # Forzar backend TkAgg
            
            # Configurar matplotlib para usar un estilo limpio
            plt.style.use('default')
            
            # Crear figura con subplots - Tamaño balanceado para pantallas estándar
            self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(14, 10))
            self.fig.suptitle('Telemetría del Robot en Tiempo Real', fontsize=14, fontweight='bold', y=0.99)
            
            # Configurar primer subplot - SPEED analógico con margen superior
            self.ax1.set_title('Control Analógico de Motores', fontweight='bold', fontsize=12, pad=15)
            self.ax1.set_ylabel('SPEED Analógico (0-255)', fontsize=11)
            self.ax1.grid(True, alpha=0.3)
            self.ax1.set_ylim(0, 255)
            
            # Configurar segundo subplot - Velocidad
            self.ax2.set_title('Velocidad de Motores', fontweight='bold', fontsize=12, pad=15)
            self.ax2.set_ylabel('Velocidad (m/s)', fontsize=11)
            self.ax2.set_xlabel('Tiempo (s)', fontsize=12)
            self.ax2.grid(True, alpha=0.3)
            self.ax2.set_ylim(0, 5.0)  # Ajustar según velocidad máxima esperada
            
            # Inicializar líneas de los gráficos - Líneas bien proporcionadas
            self.line_speed_lh, = self.ax1.plot([], [], 'b-', linewidth=3, label='SPEED Analógico LH')
            self.line_speed_rh, = self.ax1.plot([], [], 'r-', linewidth=3, label='SPEED Analógico RH')
            self.line_speed_lh_rpm, = self.ax2.plot([], [], 'b-', linewidth=3, label='Velocidad LH')
            self.line_speed_rh_rpm, = self.ax2.plot([], [], 'r-', linewidth=3, label='Velocidad RH')
            
            # Agregar leyendas con tamaño apropiado
            self.ax1.legend(loc='upper right', fontsize=11)
            self.ax2.legend(loc='upper right', fontsize=11)
            
            # Ajustar espaciado con más margen para evitar títulos montados
            self.fig.tight_layout(pad=3.5, rect=[0, 0, 1, 0.96])
            
            # Integrar matplotlib con tkinter
            self.canvas = FigureCanvasTkAgg(self.fig, frame)
            self.canvas.draw()
            self.canvas.get_tk_widget().pack(fill="both", expand=True)
            
            # Aplicar tema inicial a los gráficos
            self.update_graph_theme()
            
            # Iniciar animación de gráficos - Intervalo optimizado para mejor rendimiento
            self.animation = FuncAnimation(self.fig, self.update_graphs, interval=250, blit=False, cache_frame_data=False)
            
        except Exception as e:
            # Si matplotlib falla, mostrar mensaje de error
            error_label = ttk.Label(frame, text=f"Error al crear gráficos: {str(e)}")
            error_label.pack(pady=20)

    def update_graphs(self, frame_num):
        """Actualizar gráficos con nuevos datos"""
        # Agregar punto de tiempo actual
        current_time = time.time() - self.start_time
        self.time_data.append(current_time)
        
        # Obtener valores actuales de SPEED analógica y velocidad
        try:
            speed_lh_analog = int(self.pin_states['speed_lh'].get())
            speed_rh_analog = int(self.pin_states['speed_rh'].get())
            speed_lh = float(self.telemetry_vars['speed_lh'].get()) if self.telemetry_vars['speed_lh'].get() != "N/A" else 0.0
            speed_rh = float(self.telemetry_vars['speed_rh'].get()) if self.telemetry_vars['speed_rh'].get() != "N/A" else 0.0
            
            # Valores obtenidos correctamente
                
        except ValueError:
            speed_lh_analog = speed_rh_analog = 0
            speed_lh = speed_rh = 0.0
        
        # Agregar datos a las colas
        self.speed_lh_data.append(speed_lh_analog)
        self.speed_rh_data.append(speed_rh_analog)
        self.speed_lh_rpm_data.append(speed_lh)
        self.speed_rh_rpm_data.append(speed_rh)
        
        # Actualizar gráficos solo si hay datos
        if len(self.time_data) > 1:
            # Actualizar líneas SPEED analógica
            self.line_speed_lh.set_data(list(self.time_data), list(self.speed_lh_data))
            self.line_speed_rh.set_data(list(self.time_data), list(self.speed_rh_data))
            
            # Actualizar líneas de velocidad RPM
            if hasattr(self, 'line_speed_lh_rpm'):
                self.line_speed_lh_rpm.set_data(list(self.time_data), list(self.speed_lh_rpm_data))
                self.line_speed_rh_rpm.set_data(list(self.time_data), list(self.speed_rh_rpm_data))
            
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

    def cleanup_initial_state(self):
        """Limpiar cualquier estado problemático al iniciar la interfaz"""
        try:
            # Limpiar teclas presionadas
            self.keys_pressed.clear()
            
            # Parar ejecución de buffer
            self.is_executing_buffer = False
            
            # Limpiar buffer de comandos
            if hasattr(self, 'command_buffer'):
                self.command_buffer.clear()
            
            # Cancelar timers activos
            if hasattr(self, 'keyboard_repeat_timer') and self.keyboard_repeat_timer:
                try:
                    self.root.after_cancel(self.keyboard_repeat_timer)
                    self.keyboard_repeat_timer = None
                except:
                    pass
                    
            if hasattr(self, 'buffer_timer') and self.buffer_timer:
                try:
                    self.root.after_cancel(self.buffer_timer)
                    self.buffer_timer = None
                except:
                    pass
                    
        except Exception as e:
            print(f"Error en cleanup_initial_state: {e}")

    def refresh_ports(self):
        ports_info = serial.tools.list_ports.comports()
        ports = [port.device for port in ports_info]
        self.port_combobox['values'] = ports
        
        # Mostrar información detallada de puertos disponibles
        print("=== PUERTOS COM DISPONIBLES ===")
        if not ports:
            print("❌ No se encontraron puertos COM")
            print("VERIFICAR:")
            print("- Conexión USB del Arduino")
            print("- Driver del Arduino instalado")
            print("- Cable USB funcionando")
            self.connection_status.set("Estado: ❌ No hay puertos COM - Verificar USB Arduino")
        else:
            print(f"✅ {len(ports)} puerto(s) encontrado(s):")
            for port_info in ports_info:
                print(f"  📍 {port_info.device} - {port_info.description}")
                if any(keyword in port_info.description.lower() for keyword in ['arduino', 'ch340', 'cp210', 'ftdi']):
                    print(f"      🎯 ARDUINO DETECTADO")
            
            # Selección automática de puerto
            if "COM6" in ports:
                self.port_combobox.set("COM6")
                print(f"🔌 COM6 seleccionado automáticamente")
            elif "COM12" in ports:
                self.port_combobox.set("COM12")
                print(f"🔌 COM12 seleccionado automáticamente")
            elif "COM3" in ports:
                self.port_combobox.set("COM3")
                print(f"🔌 COM3 seleccionado automáticamente")
            elif "COM4" in ports:
                self.port_combobox.set("COM4")
                print(f"🔌 COM4 seleccionado automáticamente")
            else:
                self.port_combobox.set(ports[0])
                print(f"🔌 {ports[0]} seleccionado automáticamente")
            
            self.connection_status.set(f"Estado: ✅ {len(ports)} puerto(s) disponible(s)")
        print("================================")

    def diagnose_usb_connection(self):
        """Función para diagnosticar problemas de conexión USB del Arduino"""
        print("\n🔍 === DIAGNÓSTICO USB ARDUINO ===")
        
        ports_info = serial.tools.list_ports.comports()
        
        if not ports_info:
            print("❌ PROBLEMA: No se detectan puertos COM")
            print("📋 SOLUCIONES:")
            print("   1. Verificar que el Arduino esté conectado por USB")
            print("   2. Probar con otro cable USB")
            print("   3. Conectar Arduino a otro puerto USB")
            print("   4. Verificar que el Arduino tenga alimentación (LED ON)")
            self.connection_status.set("Estado: ❌ No hay puertos USB - Verificar conexión física")
            return False
        
        # Buscar específicamente Arduino
        arduino_found = False
        available_ports = []
        
        for port in ports_info:
            available_ports.append(port.device)
            print(f"📍 {port.device}: {port.description}")
            
            # Identificar posibles Arduinos
            arduino_keywords = ['arduino', 'ch340', 'cp210', 'ftdi', 'serial', 'usb']
            if any(keyword in port.description.lower() for keyword in arduino_keywords):
                print(f"   🎯 POSIBLE ARDUINO: {port.hwid}")
                arduino_found = True
        
        if not arduino_found:
            print("⚠️  No se detectó Arduino específicamente")
            print("📋 POSIBLES CAUSAS:")
            print("   1. Driver del Arduino no instalado")
            print("   2. Arduino no reconocido por Windows")
            print("   3. Problema con el bootloader del Arduino")
            self.connection_status.set("Estado: ⚠️ Puertos encontrados pero sin Arduino reconocido")
        else:
            print("✅ Arduino detectado correctamente")
            self.connection_status.set(f"Estado: ✅ Arduino encontrado en {len(available_ports)} puerto(s)")
        
        print("================================\n")
        return arduino_found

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

            # Conexión más robusta con timeout CORTO para evitar trancones
            self.serial_port = serial.Serial(port, int(baud_rate), timeout=2, write_timeout=2)
            
            # Limpiar buffers
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            time.sleep(0.3)  # Tiempo reducido
            
            # Intentar comunicación con PING usando timeouts agresivos
            success = False
            print(f"[CONEXIÓN] Intentando conectar a {port}...")
            
            for attempt in range(2):  # Solo 2 intentos para evitar trancones
                print(f"[CONEXIÓN] Intento {attempt + 1}/2...")
                self.connection_status.set(f"Estado: Intento {attempt + 1}/2 en {port}...")
                self.root.update_idletasks()
                
                try:
                    # Enviar PING con manejo de errores
                    self.serial_port.write(b"PING\n")
                    self.serial_port.flush()
                    time.sleep(0.2)  # Tiempo muy reducido
                    
                    # Leer respuesta con timeout estricto
                    response_timeout = time.time() + 1.5  # 1.5 segundos máximo
                    while time.time() < response_timeout:
                        if self.serial_port.in_waiting > 0:
                            try:
                                response = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                                print(f"[CONEXIÓN] Respuesta: '{response}'")
                                
                                if response == "READY":
                                    print(f"[CONEXIÓN] ✅ READY recibido!")
                                    success = True
                                    break
                                elif response.startswith("DATA,"):
                                    print(f"[CONEXIÓN] ✅ Arduino enviando datos - conexión exitosa")
                                    success = True
                                    break
                                elif response and len(response) > 0:
                                    print(f"[CONEXIÓN] Respuesta válida recibida: {response}")
                                    # Cualquier respuesta válida indica que Arduino está funcionando
                                    success = True
                                    break
                            except Exception as read_error:
                                print(f"[CONEXIÓN] Error de lectura: {read_error}")
                        time.sleep(0.1)
                    
                except Exception as write_error:
                    print(f"[CONEXIÓN] Error de escritura: {write_error}")
                    self.connection_status.set(f"Estado: Error en intento {attempt + 1}")
                    self.root.update_idletasks()
                
                # Verificar si ya tenemos éxito antes de continuar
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
            else:
                self.connection_status.set(f"Estado: ⚠️ Sin respuesta válida de {port} - Pruebe 'Conectar Directo'")
                print(f"[CONEXIÓN] ❌ Sin respuesta válida de {port}")
                self.serial_port.close()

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
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

    def test_com6_connection(self):
        """Test específico para COM6 con diagnóstico detallado y timeouts agresivos"""
        port = "COM6"
        baud_rate = "38400"  # Configurado a 38400 baudios por defecto
        
        self.connection_status.set(f"Estado: Probando {port} @ {baud_rate}...")
        self.root.update_idletasks()
        
        test_serial = None
        try:
            # Test 1: Verificar si el puerto existe
            available_ports = [port.device for port in serial.tools.list_ports.comports()]
            if port not in available_ports:
                self.connection_status.set(f"❌ {port} no disponible. Puertos: {', '.join(available_ports)}")
                return
                
            self.connection_status.set(f"Estado: {port} encontrado, intentando conectar...")
            self.root.update_idletasks()
            
            # Test 2: Abrir puerto con timeout CORTO para evitar trancones
            test_serial = serial.Serial(port, int(baud_rate), timeout=2, write_timeout=2)
            
            self.connection_status.set(f"Estado: {port} abierto, probando comunicación...")
            self.root.update_idletasks()
            
            # Test 3: Limpiar buffers y enviar PING con timeout corto
            test_serial.flushInput()
            test_serial.flushOutput()
            time.sleep(0.5)  # Tiempo reducido
            
            # Test 4: PING rápido con timeout agresivo
            # Test 4: PING rápido con timeout agresivo
            success = False
            for attempt in range(3):  # Solo 3 intentos para evitar trancones
                self.connection_status.set(f"Estado: PING #{attempt+1} a {port}...")
                self.root.update_idletasks()
                
                try:
                    test_serial.write(b"PING\n")
                    test_serial.flush()  # Forzar envío
                    time.sleep(0.2)  # Tiempo muy corto
                    
                    # Leer respuesta con timeout corto
                    start_time = time.time()
                    response_found = False
                    
                    while (time.time() - start_time) < 1.0:  # Máximo 1 segundo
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
                                pass  # Ignorar errores de lectura
                        time.sleep(0.1)
                    
                    if response_found:
                        break
                        
                except Exception as e:
                    self.connection_status.set(f"Estado: Error en intento #{attempt+1}: {str(e)}")
                    self.root.update_idletasks()
                
                time.sleep(0.5)  # Pausa corta entre intentos
            
            if test_serial:
                test_serial.close()
            
            if success:
                self.connection_status.set(f"✅ {port} funciona! Puede usar 'Conectar' o 'Conectar Directo'")
                # Auto-seleccionar COM6
                self.port_combobox.set(port)
            else:
                self.connection_status.set(f"⚠️ {port} abierto pero sin respuesta válida del Arduino")
                
        except serial.SerialException as e:
            error_msg = str(e)
            if "semaphore timeout" in error_msg.lower():
                self.connection_status.set(f"⚠️ Timeout en {port}. Posibles causas: Arduino ocupado, cable malo, watchdog agresivo")
            elif "access is denied" in error_msg.lower():
                self.connection_status.set(f"❌ Acceso denegado a {port}. Cierre otros programas (Arduino IDE, monitor serie)")
            else:
                self.connection_status.set(f"❌ Error {port}: {error_msg}")
        except Exception as e:
            self.connection_status.set(f"❌ Error inesperado: {str(e)}")

    def bluetooth_connection(self):
        """Conexión optimizada para Bluetooth con manejo anti-trancones"""
        ports_bt = ["COM6", "COM8", "COM13", "COM19", "COM9", "COM4"]  # Prioridad a incoming
        baud_rate = "38400"
        
        self.connection_status.set("Estado: Buscando puertos Bluetooth...")
        self.root.update_idletasks()
        
        for port in ports_bt:
            # Verificar si el puerto existe
            available_ports = [p.device for p in serial.tools.list_ports.comports()]
            if port not in available_ports:
                continue
                
            self.connection_status.set(f"Estado: Probando Bluetooth {port}...")
            self.root.update_idletasks()
            
            test_conn = None
            try:
                # Usar threading.Timer para timeout en Windows
                import threading
                
                timeout_occurred = [False]
                
                def timeout_function():
                    timeout_occurred[0] = True
                    if test_conn:
                        try:
                            test_conn.close()
                        except:
                            pass
                
                # Timer de 2 segundos
                timer = threading.Timer(2.0, timeout_function)
                timer.start()
                
                try:
                    # Conexión con timeouts muy cortos
                    test_conn = serial.Serial(port, int(baud_rate), timeout=0.5, write_timeout=0.5)
                    
                    if not timeout_occurred[0]:
                        # Test rápido sin PING
                        test_conn.flushInput()
                        test_conn.flushOutput()
                        
                        # Cerrar conexión de prueba inmediatamente
                        test_conn.close()
                        test_conn = None
                        
                        # Cancelar timeout
                        timer.cancel()
                        
                        if not timeout_occurred[0]:
                            # Si llegamos aquí, el puerto funciona
                            self.connection_status.set(f"✅ Bluetooth {port} disponible - Conectando...")
                            self.root.update_idletasks()
                            
                            # Establecer conexión real usando la interfaz normal
                            self.port_combobox.set(port)
                            self.baud_rate_combobox.set(baud_rate)
                            
                            # Usar conexión directa para evitar más problemas
                            self.force_connection()
                            return
                    
                except Exception as conn_error:
                    timer.cancel()
                    if timeout_occurred[0]:
                        self.connection_status.set(f"⏰ Timeout en {port}")
                    else:
                        self.connection_status.set(f"❌ {port}: {str(conn_error)[:30]}...")
                    
            except Exception as e:
                self.connection_status.set(f"❌ Error con {port}: {str(e)[:30]}...")
                
            finally:
                # Asegurar que la conexión se cierre
                if test_conn:
                    try:
                        test_conn.close()
                    except:
                        pass
                        
            self.root.update_idletasks()
            time.sleep(0.3)  # Pausa entre intentos
                
        self.connection_status.set("❌ No se encontró puerto Bluetooth funcional")

    def emergency_disconnect(self):
        """Desconexión de emergencia para recuperar control cuando se cuelga"""
        try:
            self.connection_status.set("🚨 Desconexión de emergencia...")
            self.root.update_idletasks()
            
            # Forzar cierre de puerto serial
            if hasattr(self, 'serial_port') and self.serial_port:
                try:
                    self.serial_port.close()
                except:
                    pass
                self.serial_port = None
                
            # Resetear estado
            self.is_connected = False
            self.connect_button.config(text="Conectar")
            
            # Detener hilo de lectura si existe
            if hasattr(self, 'reading_thread') and self.reading_thread:
                try:
                    self.reading_thread = None
                except:
                    pass
                    
            # Limpiar buffer
            if hasattr(self, 'command_buffer'):
                self.command_buffer.clear()
                
            self.connection_status.set("🚨 Desconexión de emergencia completada")
            print("[EMERGENCY] Desconexión de emergencia ejecutada")
            
        except Exception as e:
            self.connection_status.set(f"🚨 Emergency error: {str(e)}")
            print(f"[EMERGENCY] Error: {e}")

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
            self.connection_status.set(f"Estado: Forzando conexión a {port}...")
            self.root.update_idletasks()
            print(f"[FORZAR CONEXIÓN] Conectando directamente a {port}...")

            # Conexión directa con timeout corto
            self.serial_port = serial.Serial(port, int(baud_rate), timeout=2)
            
            # Limpiar buffers
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            time.sleep(0.2)
            
            # Verificar que el puerto se abrió correctamente
            if self.serial_port.is_open:
                self.is_connected = True
                self.connect_button.config(text="Desconectar")
                self.force_connect_button.config(text="Desconectar")
                self.connection_status.set(f"Estado: ✅ Conectado directamente a {port}")
                print(f"[FORZAR CONEXIÓN] ✅ Conexión directa exitosa a {port}")
                
                # Iniciar hilo de lectura
                self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                self.reading_thread.start()
                
                # Enviar comando de test opcional
                try:
                    self.serial_port.write(b"STATUS\n")
                    print(f"[FORZAR CONEXIÓN] Comando STATUS enviado")
                except:
                    pass  # Ignorar errores en comando de test
            else:
                raise serial.SerialException("No se pudo abrir el puerto")

        except serial.SerialException as e:
            error_msg = str(e).lower()
            if "access is denied" in error_msg:
                final_msg = f"❌ Acceso denegado a {port}. Cierre Arduino IDE o monitor serie"
            elif "semaphore timeout" in error_msg:
                final_msg = f"⚠️ Timeout en {port}. Arduino ocupado o desconectado"
            elif "cannot find" in error_msg or "could not open port" in error_msg:
                final_msg = f"❌ Puerto {port} no encontrado. Verifique conexión USB"
            else:
                final_msg = f"❌ Error forzando conexión: {str(e)}"
            
            print(f"[FORZAR CONEXIÓN] {final_msg}")
            self.connection_status.set(f"Estado: {final_msg}")
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

    def disconnect(self):
        # Enviar comando RESET para limpiar estado del Arduino antes de desconectar
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(b"RESET\n")
                time.sleep(0.1)  # Dar tiempo al Arduino para procesar
            except:
                pass  # Ignorar errores durante la desconexión
        
        self.is_connected = False
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        self.connect_button.config(text="Conectar")
        self.force_connect_button.config(text="Conectar Directo")
        self.connection_status.set("Estado: Desconectado")
        self.update_ui_for_mode()

    def send_to_arduino(self, command_bytes):
        """Función wrapper para enviar comandos al Arduino y actualizar PWM"""
        if self.serial_port and self.serial_port.is_open:
            # Enviar comando
            self.serial_port.write(command_bytes)
            
            # Decodificar comando para análisis
            try:
                command_str = command_bytes.decode('utf-8').strip()
                # Comando enviado silenciosamente
                
                # Debugging: mostrar lo que estamos analizando
                # Analizando comando para actualizar PWM display
                
                # Actualizar PWM basado en el comando enviado
                if command_str.startswith("FORWARD,"):
                    try:
                        pwm_value = command_str.split(',')[1]
                        pwm_val = int(pwm_value)
                        self.pin_states['pwm_lh'].set(str(pwm_val))
                        self.pin_states['pwm_rh'].set(str(pwm_val))
                        # PWM actualizado para ambos motores
                    except (IndexError, ValueError) as e:
                        print(f"[ERROR] No se pudo extraer PWM de '{command_str}': {e}")
                elif command_str in ["LEFT", "RIGHT", "BACKWARD"]:
                    # Para estos comandos, usar un valor por defecto
                    pwm_val = 150  # Valor por defecto
                    self.pin_states['pwm_lh'].set(str(pwm_val))
                    self.pin_states['pwm_rh'].set(str(pwm_val))
                    # PWM actualizado para comando específico
                elif command_str == "STOP":
                    self.pin_states['pwm_lh'].set("0")
                    self.pin_states['pwm_rh'].set("0")
                    # STOP: PWM reiniciado a 0
                else:
                    # Comando no reconocido - sin acción
                    pass
            except Exception as e:
                print(f"Error analizando comando: {e}")

    def send_robot_command(self, command):
        speed = int(self.turn_speed_slider.get())
        
        # Manejar comandos de SPEED variable para avanzar de forma SEGURA
        if command == "FORWARD+":
            # Incremento seguro de 0.05 SPEED por vez
            self.forward_speed = min(20, self.forward_speed + 0.05)  # Incremento de 0.05
            self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
            command = "FORWARD"  # Enviar FORWARD al Arduino
        elif command == "FORWARD-":
            # Decremento seguro de 0.05 SPEED por vez (mínimo 0 para permitir parada completa)
            self.forward_speed = max(0, self.forward_speed - 0.05)  # Decremento de 0.05
            self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
            command = "FORWARD"  # Enviar FORWARD al Arduino
        
        # Manejar comandos de SPEED variable para retroceder de forma SEGURA
        elif command == "BACKWARD+":
            # Incremento seguro de 0.05 SPEED por vez
            old_speed = self.backward_speed
            self.backward_speed = min(20, self.backward_speed + 0.05)  # Incremento de 0.05
            self.backward_speed_label.config(text=f"SPEED Retroceso: {self.backward_speed}")
            print(f"[DEBUG] BACKWARD+: {old_speed} -> {self.backward_speed}")
            command = "BACKWARD"  # Enviar BACKWARD al Arduino
        elif command == "BACKWARD-":
            # Decremento seguro de 0.05 SPEED por vez (mínimo 0 para permitir parada completa)
            old_speed = self.backward_speed
            self.backward_speed = max(0, self.backward_speed - 0.05)  # Decremento de 0.05
            self.backward_speed_label.config(text=f"SPEED Retroceso: {self.backward_speed}")
            print(f"[DEBUG] BACKWARD-: {old_speed} -> {self.backward_speed}")
            command = "BACKWARD"  # Enviar BACKWARD al Arduino
        
        if self.operation_mode.get() == "Online" and self.is_connected:
            # Solo actualizar tabla de estados en modo Online
            self.update_pin_status_table(command, speed)
            
            try:
                # LÓGICA ROBOT DIFERENCIAL: Para giros, detener una rueda y mover la otra
                if command == "LEFT":
                    # Giro izquierda: rueda izquierda para, rueda derecha avanza a PWM 14
                    self.execute_differential_turn("LEFT", 14)
                elif command == "RIGHT":
                    # Giro derecha: rueda derecha para, rueda izquierda avanza a PWM 14  
                    self.execute_differential_turn("RIGHT", 14)
                elif command == "FORWARD":
                    # Avance: ambas ruedas a la misma velocidad
                    self.current_pwm_lh = self.forward_speed
                    self.current_pwm_rh = self.forward_speed
                    full_command = f"{command},{self.forward_speed}\n"
                    self.send_to_arduino(full_command.encode('utf-8'))
                    
                    # Actualizar SPEED en interfaz
                    self.pin_states['pwm_lh'].set(str(self.forward_speed))
                    self.pin_states['pwm_rh'].set(str(self.forward_speed))
                    print(f"[ROBOT DIFERENCIAL] FORWARD: SPEED LH={self.forward_speed}, RH={self.forward_speed}")
                    
                elif command == "BACKWARD":
                    # Retroceso: ambas ruedas hacia atrás a la misma velocidad
                    self.current_pwm_lh = self.backward_speed
                    self.current_pwm_rh = self.backward_speed
                    full_command = f"{command},{self.backward_speed}\n"
                    print(f"[DEBUG] Enviando BACKWARD command: {full_command.strip()}")
                    self.send_to_arduino(full_command.encode('utf-8'))
                    
                    # Actualizar PWM en interfaz
                    self.pin_states['pwm_lh'].set(str(self.backward_speed))
                    self.pin_states['pwm_rh'].set(str(self.backward_speed))
                    print(f"[ROBOT DIFERENCIAL] BACKWARD: PWM LH={self.backward_speed}, RH={self.backward_speed}")
                    
                elif command == "STOP":
                    # Parada completa: ambas ruedas a 0 y resetear velocidades
                    self.current_pwm_lh = 0
                    self.current_pwm_rh = 0
                    self.forward_speed = 0  # Resetear velocidad de avance a valor inicial
                    self.backward_speed = 0  # Resetear velocidad de retroceso a valor inicial
                    full_command = f"{command}\n"
                    self.send_to_arduino(full_command.encode('utf-8'))
                    
                    # Actualizar PWM en interfaz
                    self.pin_states['pwm_lh'].set("0")
                    self.pin_states['pwm_rh'].set("0")
                    # Actualizar labels de velocidad
                    self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
                    self.backward_speed_label.config(text=f"SPEED Retroceso: {self.backward_speed}")
                    print(f"[ROBOT DIFERENCIAL] STOP: PWM LH=0, RH=0, SPEEDS reset a 0")
                    
                else:
                    # Otros comandos se envían directamente
                    full_command = f"{command}\n"
                    self.send_to_arduino(full_command.encode('utf-8'))
                    
            except Exception as e:
                pass  # Connection errors handled elsewhere
    
    def execute_differential_turn(self, direction, speed):
        """
        Ejecuta un giro diferencial con secuencia segura:
        1. Decelerar gradualmente si hay movimiento
        2. Detener una rueda específica
        3. Mover la otra rueda para girar
        """
        try:
            if direction == "LEFT":
                # Giro izquierda: detener rueda izquierda, mover rueda derecha a PWM 14
                print(f"[ROBOT DIFERENCIAL] Iniciando giro LEFT con PWM 14")
                
                # Primero decelerar si hay movimiento previo
                if self.current_pwm_lh > 0 or self.current_pwm_rh > 0:
                    self.send_to_arduino("STOP\n".encode('utf-8'))
                    print("[ROBOT DIFERENCIAL] Decelerando antes del giro...")
                
                # Configurar PWM para giro izquierdo: LH=0, RH=14
                self.current_pwm_lh = 0      # Rueda izquierda parada
                self.current_pwm_rh = 14     # Rueda derecha a PWM 14
                
                # Enviar comando al Arduino
                full_command = f"LEFT,14\n"
                self.send_to_arduino(full_command.encode('utf-8'))
                
                # Actualizar PWM en interfaz
                self.pin_states['pwm_lh'].set("0")
                self.pin_states['pwm_rh'].set("14")
                print(f"[ROBOT DIFERENCIAL] GIRO LEFT: PWM LH=0, RH=14")
                
            elif direction == "RIGHT":
                # Giro derecha: detener rueda derecha, mover rueda izquierda a PWM 14
                print(f"[ROBOT DIFERENCIAL] Iniciando giro RIGHT con PWM 14")
                
                # Primero decelerar si hay movimiento previo
                if self.current_pwm_lh > 0 or self.current_pwm_rh > 0:
                    self.send_to_arduino("STOP\n".encode('utf-8'))
                    print("[ROBOT DIFERENCIAL] Decelerando antes del giro...")
                
                # Configurar PWM para giro derecho: LH=14, RH=0
                self.current_pwm_lh = 14     # Rueda izquierda a PWM 14
                self.current_pwm_rh = 0      # Rueda derecha parada
                
                # Enviar comando al Arduino
                full_command = f"RIGHT,14\n"
                self.send_to_arduino(full_command.encode('utf-8'))
                
                # Actualizar PWM en interfaz
                self.pin_states['pwm_lh'].set("14")
                self.pin_states['pwm_rh'].set("0")
                print(f"[ROBOT DIFERENCIAL] GIRO RIGHT: PWM LH=14, RH=0")
                
            # Marcar estado de giro
            self.is_turning = True
            self.turn_direction = direction
            
        except Exception as e:
            print(f"[ERROR] execute_differential_turn: {e}")
            pass

    def add_command_to_buffer(self, command, speed=None, delay=500):
        """
        Añade un comando al buffer para ejecución secuencial.
        delay: tiempo en ms entre comandos para permitir ejecución física
        """
        command_data = {
            'command': command,
            'speed': speed,
            'delay': delay
        }
        self.command_buffer.append(command_data)
        # Comando añadido al buffer
        
        # Si no se está ejecutando, iniciar ejecución
        if not self.is_executing_buffer:
            self.execute_next_buffer_command()
    
    def execute_next_buffer_command(self):
        """
        Ejecuta el siguiente comando del buffer con delay apropiado
        """
        if not self.command_buffer:
            self.is_executing_buffer = False
            # Cola de comandos vacía
            return
            
        if self.is_executing_buffer:
            return  # Ya se está ejecutando
            
        self.is_executing_buffer = True
        command_data = self.command_buffer.popleft()
        
        command = command_data['command']
        speed = command_data.get('speed')
        delay = command_data.get('delay', 500)
        
        print(f"[BUFFER] Ejecutando: {command} (velocidad: {speed})")
        
        # Ejecutar el comando inmediatamente (sin buffer recursivo)
        if speed is not None:
            self.execute_direct_command(command, speed)
        else:
            self.execute_direct_command(command)
        
        # Programar el siguiente comando con delay
        if self.command_buffer:
            self.buffer_timer = self.root.after(delay, self.execute_next_buffer_command)
        else:
            self.is_executing_buffer = False
            print("[BUFFER] Ejecución de buffer completada")
    
    def execute_direct_command(self, command, speed=None):
        """
        Ejecuta un comando directamente sin usar el buffer (para evitar recursión)
        """
        try:
            if command in ["LEFT", "RIGHT"]:
                if speed is None:
                    speed = int(self.turn_speed_slider.get())
                self.execute_differential_turn(command, speed)
            elif command == "FORWARD":
                pwm = self.forward_speed if speed is None else speed
                self.current_pwm_lh = pwm
                self.current_pwm_rh = pwm
                full_command = f"{command},{pwm}\n"
                self.send_to_arduino(full_command.encode('utf-8'))
                self.pin_states['pwm_lh'].set(str(pwm))
                self.pin_states['pwm_rh'].set(str(pwm))
                print(f"[BUFFER DIRECT] FORWARD: SPEED LH={pwm}, RH={pwm}")
            elif command == "BACKWARD":
                if speed is None:
                    speed = int(self.turn_speed_slider.get())
                self.current_pwm_lh = speed
                self.current_pwm_rh = speed
                full_command = f"{command},{speed}\n"
                self.send_to_arduino(full_command.encode('utf-8'))
                self.pin_states['pwm_lh'].set(str(speed))
                self.pin_states['pwm_rh'].set(str(speed))
                print(f"[BUFFER DIRECT] BACKWARD: PWM LH={speed}, RH={speed}")
            elif command == "STOP":
                self.current_pwm_lh = 0
                self.current_pwm_rh = 0
                full_command = f"{command}\n"
                self.send_to_arduino(full_command.encode('utf-8'))
                self.pin_states['pwm_lh'].set("0")
                self.pin_states['pwm_rh'].set("0")
                print(f"[BUFFER DIRECT] STOP: PWM LH=0, RH=0")
        except Exception as e:
            print(f"[ERROR] execute_direct_command: {e}")
    
    def clear_command_buffer(self):
        """
        Limpia el buffer de comandos y detiene la ejecución
        """
        self.command_buffer.clear()
        self.is_executing_buffer = False
        if self.buffer_timer:
            self.root.after_cancel(self.buffer_timer)
            self.buffer_timer = None
        print("[BUFFER] Buffer limpiado y ejecución detenida")

    def cleanup_initial_state(self):
        """
        Limpia el estado inicial para evitar problemas de bucles infinitos
        """
        # Limpiar teclas presionadas
        self.keys_pressed.clear()
        
        # Limpiar buffer de comandos
        self.clear_command_buffer()
        
        # Cancelar cualquier timer activo
        if hasattr(self, 'keyboard_repeat_timer') and self.keyboard_repeat_timer:
            self.root.after_cancel(self.keyboard_repeat_timer)
            self.keyboard_repeat_timer = None
            
        # Reset de variables de control
        self.is_turning = False
        self.turn_direction = None
        self.current_direction = None
        
        print("[CLEANUP] Estado inicial limpiado")

    def send_inversion_command(self, motor):
        state = 1 if (self.invert_dir_lh.get() if motor == 'L' else self.invert_dir_rh.get()) else 0
        if self.operation_mode.get() == "Online" and self.is_connected:
            try:
                command = f"INVERT,{motor},{state}\n"
                self.send_to_arduino(command.encode('utf-8'))
            except Exception as e:
                pass  # Connection errors handled elsewhere

    def read_serial_data(self):
        while self.is_connected:
            try:
                if self.serial_port and self.serial_port.in_waiting:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    
                    # Mostrar datos recibidos importantes (excepto HEARTBEAT)
                    if line:
                        
                        # Mostrar datos recibidos importantes (excepto HEARTBEAT)
                        if line != "HEARTBEAT":
                            print(f"Datos recibidos: {line}")
                            
                            # PROCESAMIENTO PWM de confirmaciones Arduino
                            if "RECIBIDO:FORWARD," in line:
                                try:
                                    # Extraer PWM: "RECIBIDO:FORWARD,60" -> "60"
                                    pwm_str = line.split("RECIBIDO:FORWARD,")[1]
                                    pwm_val = int(pwm_str.strip())
                                    self.pin_states['pwm_lh'].set(str(pwm_val))
                                    self.pin_states['pwm_rh'].set(str(pwm_val))
                                    print(f"[PWM CONFIRMADO] FORWARD: LH={pwm_val}, RH={pwm_val}")
                                except (IndexError, ValueError):
                                    pass  # Ignorar errores de parsing
                            elif "RECIBIDO:LEFT," in line:
                                try:
                                    # Extraer velocidad: "RECIBIDO:LEFT,100" -> "100"
                                    speed_str = line.split("RECIBIDO:LEFT,")[1]
                                    speed_val = int(speed_str.strip())
                                    # Robot diferencial: LEFT = rueda izquierda para, derecha en movimiento
                                    self.pin_states['pwm_lh'].set("0")
                                    self.pin_states['pwm_rh'].set(str(speed_val))
                                    print(f"[PWM CONFIRMADO] LEFT: LH=0, RH={speed_val}")
                                except (IndexError, ValueError):
                                    pass
                            elif "RECIBIDO:RIGHT," in line:
                                try:
                                    # Extraer velocidad: "RECIBIDO:RIGHT,100" -> "100"
                                    speed_str = line.split("RECIBIDO:RIGHT,")[1]
                                    speed_val = int(speed_str.strip())
                                    # Robot diferencial: RIGHT = rueda derecha para, izquierda en movimiento
                                    self.pin_states['pwm_lh'].set(str(speed_val))
                                    self.pin_states['pwm_rh'].set("0")
                                    print(f"[PWM CONFIRMADO] RIGHT: LH={speed_val}, RH=0")
                                except (IndexError, ValueError):
                                    pass
                            elif "RECIBIDO:BACKWARD," in line:
                                try:
                                    # Extraer velocidad: "RECIBIDO:BACKWARD,100" -> "100"
                                    speed_str = line.split("RECIBIDO:BACKWARD,")[1]
                                    speed_val = int(speed_str.strip())
                                    self.pin_states['pwm_lh'].set(str(speed_val))
                                    self.pin_states['pwm_rh'].set(str(speed_val))
                                    print(f"[PWM CONFIRMADO] BACKWARD: LH={speed_val}, RH={speed_val}")
                                except (IndexError, ValueError):
                                    pass
                            elif "RECIBIDO:STOP" in line:
                                self.pin_states['pwm_lh'].set("0")
                                self.pin_states['pwm_rh'].set("0")
                                print(f"[PWM CONFIRMADO] STOP: LH=0, RH=0")
                    
                    # Procesar datos de telemetría
                    if line.startswith("DATA,") or (',' in line and len(line.split(',')) >= 4):
                        # Remover prefijo "DATA," si existe
                        if line.startswith("DATA,"):
                            line = line[5:]  # Remover "DATA,"
                        
                        parts = line.split(',')
                        if len(parts) >= 21:  # Nuevo formato con ENABLE, DIR y OPEN_LOOP_MODE
                            try:
                                (speed_lh, speed_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh, 
                                 pid_enabled, target_lh, target_rh, feedback_lh, feedback_rh, error_lh, error_rh,
                                 enable_lh, enable_rh, dir_lh, dir_rh, open_loop_mode) = parts[:20]
                                
                                # Validar que son números con conversión segura
                                speed_lh_val = self.safe_int(speed_lh)
                                speed_rh_val = self.safe_int(speed_rh)
                                rpm_lh_val = self.safe_float(rpm_lh)
                                rpm_rh_val = self.safe_float(rpm_rh)
                                kmh_lh_val = self.safe_float(kmh_lh)
                                kmh_rh_val = self.safe_float(kmh_rh)
                                pulses_lh_val = self.safe_int(pulses_lh)
                                pulses_rh_val = self.safe_int(pulses_rh)
                                pid_enabled_val = self.safe_int(pid_enabled)
                                target_lh_val = self.safe_float(target_lh)
                                target_rh_val = self.safe_float(target_rh)
                                feedback_lh_val = self.safe_float(feedback_lh)
                                feedback_rh_val = self.safe_float(feedback_rh)
                                error_lh_val = self.safe_float(error_lh)
                                error_rh_val = self.safe_float(error_rh)
                                enable_lh_val = self.safe_int(enable_lh)
                                enable_rh_val = self.safe_int(enable_rh)
                                dir_lh_val = self.safe_int(dir_lh)
                                dir_rh_val = self.safe_int(dir_rh)
                                open_loop_mode_val = self.safe_int(open_loop_mode)
                                
                                # Actualizar datos para gráficos
                                with self.data_lock:
                                    self.speed_lh_data.append(speed_lh_val)
                                    self.speed_rh_data.append(speed_rh_val)
                                    self.rpm_lh_data.append(rpm_lh_val)
                                    self.rpm_rh_data.append(rpm_rh_val)
                                    self.kmh_lh_data.append(kmh_lh_val)
                                    self.kmh_rh_data.append(kmh_rh_val)
                                    self.pulses_lh_data.append(pulses_lh_val)
                                    self.pulses_rh_data.append(pulses_rh_val)
                                    # Datos PID
                                    self.pid_enabled_data.append(pid_enabled_val)
                                    self.target_lh_data.append(target_lh_val)
                                    self.target_rh_data.append(target_rh_val)
                                    self.feedback_lh_data.append(feedback_lh_val)
                                    self.feedback_rh_data.append(feedback_rh_val)
                                    self.error_lh_data.append(error_lh_val)
                                    self.error_rh_data.append(error_rh_val)
                                    # Datos de pines ENABLE y DIR
                                    if not hasattr(self, 'enable_lh_data'):
                                        self.enable_lh_data = deque(maxlen=100)
                                        self.enable_rh_data = deque(maxlen=100)
                                        self.dir_lh_data = deque(maxlen=100)
                                        self.dir_rh_data = deque(maxlen=100)
                                    self.enable_lh_data.append(enable_lh_val)
                                    self.enable_rh_data.append(enable_rh_val)
                                    self.dir_lh_data.append(dir_lh_val)
                                    self.dir_rh_data.append(dir_rh_val)
                                    self.time_data.append(time.time())
                                    
                                    # Mantener solo los últimos 100 puntos
                                    max_points = 100
                                    for data_list in [self.speed_lh_data, self.speed_rh_data, self.rpm_lh_data, 
                                                    self.rpm_rh_data, self.kmh_lh_data, self.kmh_rh_data,
                                                    self.pulses_lh_data, self.pulses_rh_data, 
                                                    self.pid_enabled_data, self.target_lh_data, self.target_rh_data,
                                                    self.feedback_lh_data, self.feedback_rh_data, 
                                                    self.error_lh_data, self.error_rh_data, self.time_data]:
                                        if len(data_list) > max_points:
                                            data_list[:] = data_list[-max_points:]
                                
                                # Actualizar labels en tiempo real con estado de pines
                                self.root.after(0, self.update_telemetry_labels_with_pins, 
                                               speed_lh_val, speed_rh_val, rpm_lh_val, rpm_rh_val, 
                                               kmh_lh_val, kmh_rh_val, pulses_lh_val, pulses_rh_val,
                                               pid_enabled_val, target_lh_val, target_rh_val, 
                                               feedback_lh_val, feedback_rh_val, error_lh_val, error_rh_val,
                                               enable_lh_val, enable_rh_val, dir_lh_val, dir_rh_val, open_loop_mode_val)
                                               
                            except ValueError as e:
                                print(f"Error parsing safety telemetry: {e}")
                                
                        elif len(parts) >= 16:  # Formato PID sin seguridad (compatibilidad)
                            try:
                                (pwm_lh, pwm_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh, 
                                 pid_enabled, target_lh, target_rh, feedback_lh, feedback_rh, error_lh, error_rh) = parts[:15]
                                
                                # Validar que son números con conversión segura
                                pwm_lh_val = self.safe_int(pwm_lh)
                                pwm_rh_val = self.safe_int(pwm_rh)
                                rpm_lh_val = self.safe_float(rpm_lh)
                                rpm_rh_val = self.safe_float(rpm_rh)
                                kmh_lh_val = self.safe_float(kmh_lh)
                                kmh_rh_val = self.safe_float(kmh_rh)
                                pulses_lh_val = self.safe_int(pulses_lh)
                                pulses_rh_val = self.safe_int(pulses_rh)
                                pid_enabled_val = self.safe_int(pid_enabled)
                                target_lh_val = self.safe_float(target_lh)
                                target_rh_val = self.safe_float(target_rh)
                                feedback_lh_val = self.safe_float(feedback_lh)
                                feedback_rh_val = self.safe_float(feedback_rh)
                                error_lh_val = self.safe_float(error_lh)
                                error_rh_val = self.safe_float(error_rh)
                                
                                # Actualizar datos para gráficos
                                with self.data_lock:
                                    self.pwm_lh_data.append(pwm_lh_val)
                                    self.pwm_rh_data.append(pwm_rh_val)
                                    self.rpm_lh_data.append(rpm_lh_val)
                                    self.rpm_rh_data.append(rpm_rh_val)
                                    self.kmh_lh_data.append(kmh_lh_val)
                                    self.kmh_rh_data.append(kmh_rh_val)
                                    self.pulses_lh_data.append(pulses_lh_val)
                                    self.pulses_rh_data.append(pulses_rh_val)
                                    # Nuevos datos PID
                                    self.pid_enabled_data.append(pid_enabled_val)
                                    self.target_lh_data.append(target_lh_val)
                                    self.target_rh_data.append(target_rh_val)
                                    self.feedback_lh_data.append(feedback_lh_val)
                                    self.feedback_rh_data.append(feedback_rh_val)
                                    self.error_lh_data.append(error_lh_val)
                                    self.error_rh_data.append(error_rh_val)
                                    self.time_data.append(time.time())
                                    
                                    # Mantener solo los últimos 100 puntos
                                    max_points = 100
                                    for data_list in [self.pwm_lh_data, self.pwm_rh_data, self.rpm_lh_data, 
                                                    self.rpm_rh_data, self.kmh_lh_data, self.kmh_rh_data,
                                                    self.pulses_lh_data, self.pulses_rh_data, 
                                                    self.pid_enabled_data, self.target_lh_data, self.target_rh_data,
                                                    self.feedback_lh_data, self.feedback_rh_data, 
                                                    self.error_lh_data, self.error_rh_data, self.time_data]:
                                        if len(data_list) > max_points:
                                            data_list[:] = data_list[-max_points:]
                                
                                # Actualizar labels en tiempo real
                                self.root.after(0, self.update_telemetry_labels_with_pid, 
                                               pwm_lh_val, pwm_rh_val, rpm_lh_val, rpm_rh_val, 
                                               kmh_lh_val, kmh_rh_val, pulses_lh_val, pulses_rh_val,
                                               pid_enabled_val, target_lh_val, target_rh_val, 
                                               feedback_lh_val, feedback_rh_val, error_lh_val, error_rh_val)
                                               
                            except ValueError as e:
                                print(f"Error parsing PID telemetry: {e}")
                                
                        elif len(parts) >= 8:  # Formato extendido sin PID (compatibilidad)
                            try:
                                pwm_lh, pwm_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh = parts[:8]
                                # Validar que son números con conversión segura
                                pwm_lh_val = self.safe_int(pwm_lh)
                                pwm_rh_val = self.safe_int(pwm_rh)
                                rpm_lh_val = self.safe_float(rpm_lh)
                                rpm_rh_val = self.safe_float(rpm_rh)
                                kmh_lh_val = self.safe_float(kmh_lh)
                                kmh_rh_val = self.safe_float(kmh_rh)
                                pulses_lh_val = self.safe_int(pulses_lh)
                                pulses_rh_val = self.safe_int(pulses_rh)
                                
                                # Actualizar datos para gráficos
                                with self.data_lock:
                                    self.pwm_lh_data.append(pwm_lh_val)
                                    self.pwm_rh_data.append(pwm_rh_val)
                                    self.rpm_lh_data.append(rpm_lh_val)
                                    self.rpm_rh_data.append(rpm_rh_val)
                                    self.kmh_lh_data.append(kmh_lh_val)
                                    self.kmh_rh_data.append(kmh_rh_val)
                                    self.pulses_lh_data.append(pulses_lh_val)
                                    self.pulses_rh_data.append(pulses_rh_val)
                                    self.time_data.append(time.time())
                                    
                                    # Mantener solo los últimos 100 puntos
                                    max_points = 100
                                    for data_list in [self.pwm_lh_data, self.pwm_rh_data, self.rpm_lh_data, 
                                                    self.rpm_rh_data, self.kmh_lh_data, self.kmh_rh_data,
                                                    self.pulses_lh_data, self.pulses_rh_data, self.time_data]:
                                        if len(data_list) > max_points:
                                            data_list[:] = data_list[-max_points:]
                                
                                # Actualizar labels en tiempo real
                                self.root.after(0, self.update_telemetry_labels, 
                                               pwm_lh_val, pwm_rh_val, rpm_lh_val, rpm_rh_val, 
                                               kmh_lh_val, kmh_rh_val, pulses_lh_val, pulses_rh_val)
                                               
                            except ValueError as e:
                                print(f"Error parsing extended telemetry: {e}")
                                
                        elif len(parts) >= 4:  # Formato legacy (compatibilidad)
                            try:
                                pwm_lh, pwm_rh, pulses_lh, pulses_rh = parts[:4]
                                # Validar que son números con conversión segura
                                pwm_lh_val = self.safe_int(pwm_lh)
                                pwm_rh_val = self.safe_int(pwm_rh)
                                pulses_lh_val = self.safe_int(pulses_lh)
                                pulses_rh_val = self.safe_int(pulses_rh)
                                
                                # Actualizar variables de telemetría
                                # Ya no necesitamos rpm_lh/rpm_rh, PWM Actual usa pin_states
                                self.telemetry_vars['pulses_lh'].set(f"{pulses_lh_val}")
                                self.telemetry_vars['pulses_rh'].set(f"{pulses_rh_val}")
                                
                                # Actualizar estados de pines para tabla (esto es lo que se muestra en PWM Actual)
                                self.pin_states['pwm_lh'].set(pwm_lh)
                                self.pin_states['pwm_rh'].set(pwm_rh)
                                
                                # DEBUG: Verificar actualización
                                print(f"[DEBUG] PWM LH: {pwm_lh}, RH: {pwm_rh}")
                                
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
        self.test_com6_button.config(state=new_state)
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

    def change_control_mode(self):
        """Cambiar entre modo lazo abierto y cerrado"""
        if not self.is_connected:
            print("Error: Robot no conectado")
            return
            
        mode = self.control_mode.get()
        if mode == "Lazo Abierto":
            self.open_loop_mode = True
            self.send_robot_command("OPEN_LOOP")
            print("🔓 Modo Lazo Abierto activado - Control directo de velocidad analógica")
        elif mode == "Lazo Cerrado":
            self.open_loop_mode = False
            self.send_robot_command("CLOSED_LOOP")
            print("🔒 Modo Lazo Cerrado activado - Control PID con retroalimentación")

    def update_analog_speed(self, value=None):
        """Actualizar velocidad analógica en tiempo real"""
        if not self.is_connected or not self.open_loop_mode:
            return
            
        speed_lh = int(self.analog_lh_slider.get())
        speed_rh = int(self.analog_rh_slider.get())
        command = f"ANALOG_SPEED,{speed_lh},{speed_rh}"
        
        # CORECCIÓN: Enviar directamente al Arduino en lugar de usar send_robot_command
        try:
            full_command = f"{command}\n"
            self.send_to_arduino(full_command.encode('utf-8'))
            print(f"[ANALOG_SPEED] Enviado: {command} -> LH={speed_lh}, RH={speed_rh}")
            
            # Actualizar la interfaz para mostrar los valores PWM actuales
            self.pin_states['pwm_lh'].set(str(speed_lh))
            self.pin_states['pwm_rh'].set(str(speed_rh))
            
        except Exception as e:
            print(f"[ERROR] No se pudo enviar ANALOG_SPEED: {e}")
        
    def analog_stop(self):
        """Parar motores en modo analógico y resetear velocidades"""
        self.analog_lh_slider.set(0)
        self.analog_rh_slider.set(0)
        self.forward_speed = 0  # Resetear velocidad de avance a valor inicial
        self.backward_speed = 0  # Resetear velocidad de retroceso a valor inicial
        self.forward_speed_label.config(text=f"SPEED Avance: {self.forward_speed}")
        self.backward_speed_label.config(text=f"SPEED Retroceso: {self.backward_speed}")
        self.update_analog_speed()
        
    def analog_sync(self):
        """Sincronizar velocidades de ambos motores"""
        avg_speed = (self.analog_lh_slider.get() + self.analog_rh_slider.get()) / 2
        self.analog_lh_slider.set(avg_speed)
        self.analog_rh_slider.set(avg_speed)
        self.update_analog_speed()
        
    def analog_forward_half(self):
        """Configurar ambos motores a velocidad media (128)"""
        self.analog_lh_slider.set(128)
        self.analog_rh_slider.set(128)
        self.update_analog_speed()

    def toggle_dark_mode(self):
        """Alternar entre modo oscuro y claro"""
        self.apply_theme()

    def setup_keyboard_control(self):
        """Configurar eventos de teclado para control del robot"""
        self.root.focus_set()  # Hacer que la ventana pueda recibir eventos de teclado
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.bind('<KeyRelease>', self.on_key_release)
        self.root.bind('<FocusIn>', lambda e: self.root.focus_set())
        
        # Limpiar estado inicial después de configurar todo
        self.cleanup_initial_state()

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
            # Si estaba en reversa, cambiar a forward y resetear SPEED
            self.is_reversing = False
            self.forward_speed = 0
        
        # Incrementar PWM como el botón AVANZAR+
        self.send_robot_command("FORWARD+")
        self.current_direction = "FORWARD"
        
        # Configurar repetición automática
        self.schedule_key_repeat("FORWARD+")

    def handle_backward_key(self):
        """Manejar tecla hacia abajo - equivale a AVANZAR- o RETROCEDER"""
        if not self.is_reversing and self.forward_speed > 0:
            # Si está avanzando, decrementar SPEED (AVANZAR-)
            self.send_robot_command("FORWARD-")
            self.current_direction = "FORWARD"
        else:
            # Si SPEED llegó a 0 o ya está en reversa, cambiar a retroceder
            if not self.is_reversing:
                self.is_reversing = True
                self.forward_speed = 0
            
            # Incrementar SPEED en reversa
            reverse_speed = min(self.keyboard_speed, self.forward_speed + 10)
            self.send_robot_command(f"BACKWARD,{reverse_speed}")
            self.forward_speed = reverse_speed
            self.current_direction = "BACKWARD"
        
        # Configurar repetición automática
        command = "FORWARD-" if not self.is_reversing else "BACKWARD"
        self.schedule_key_repeat(command)

    def handle_turn_key(self, direction):
        """Manejar teclas de giro con lógica diferencial"""
        speed = int(self.turn_speed_slider.get())
        
        # Para robot diferencial, necesitamos enviar solo el comando de dirección
        # El sistema diferencial manejará la velocidad internamente
        print(f"[TECLADO] Procesando giro {direction} con velocidad {speed}")
        
        # Usar buffer para cambios de dirección seguros
        if self.is_turning and self.turn_direction != direction:
            # Si ya está girando en otra dirección, primero parar
            print(f"[TECLADO] Cambiando dirección: {self.turn_direction} -> {direction}")
            self.add_command_to_buffer("STOP", delay=200)
            self.add_command_to_buffer(direction, speed=speed, delay=300)
        else:
            # Envío directo si no hay conflicto
            self.send_robot_command(direction)
        
        self.current_direction = direction
        
        # Configurar repetición automática con el comando correcto
        self.schedule_key_repeat(direction)

    def schedule_key_repeat(self, command):
        """Programar repetición automática de comando - DESACTIVADO para evitar bucles"""
        # TEMPORALMENTE DESACTIVADO para evitar bucles infinitos
        return
        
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
                if not self.is_reversing and self.forward_speed > 0:
                    self.send_robot_command("FORWARD-")
                    self.schedule_key_repeat("FORWARD-")
                else:
                    # Cambiar a retroceder
                    self.handle_backward_key()
        elif command == "BACKWARD":
            if 'down' in self.keys_pressed or 's' in self.keys_pressed:
                reverse_speed = min(self.keyboard_speed, self.forward_speed + 10)
                self.send_robot_command(f"BACKWARD,{reverse_speed}")
                self.forward_speed = reverse_speed
                self.schedule_key_repeat("BACKWARD")
        elif command == "LEFT":
            if ('left' in self.keys_pressed or 'a' in self.keys_pressed):
                self.send_robot_command("LEFT")
                self.schedule_key_repeat(command)
        elif command == "RIGHT":
            if ('right' in self.keys_pressed or 'd' in self.keys_pressed):
                self.send_robot_command("RIGHT")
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
        status_text = f"SPEED: {self.forward_speed}"
        
        if self.current_direction:
            direction_text = "REVERSA" if self.is_reversing else self.current_direction
            status_text += f" | Dirección: {direction_text}"
        
        if self.keys_pressed:
            pressed_keys = ", ".join(sorted(self.keys_pressed))
            status_text += f" | Teclas: {pressed_keys}"
            
        self.keyboard_status_label.config(text=status_text)

    def update_telemetry_labels(self, pwm_lh, pwm_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh):
        """Actualizar labels de telemetría con datos extendidos"""
        try:
            # Actualizar PWM (valores existentes)
            if hasattr(self, 'pin_states'):
                self.pin_states['pwm_lh'].set(str(pwm_lh))
                self.pin_states['pwm_rh'].set(str(pwm_rh))
            
            # Actualizar telemetría extendida si existe
            if hasattr(self, 'telemetry_vars'):
                # Actualizar RPM
                if 'rpm_lh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_lh'].set(f"{rpm_lh:.1f}")
                if 'rpm_rh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_rh'].set(f"{rpm_rh:.1f}")
                
                # Actualizar km/h
                if 'kmh_lh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_lh'].set(f"{kmh_lh:.2f}")
                if 'kmh_rh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_rh'].set(f"{kmh_rh:.2f}")
                
                # Actualizar pulsos
                if 'pulses_lh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_lh'].set(str(pulses_lh))
                if 'pulses_rh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_rh'].set(str(pulses_rh))
                    
        except Exception as e:
            print(f"Error updating telemetry labels: {e}")

    def update_telemetry_labels_with_pid(self, pwm_lh, pwm_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh,
                                        pid_enabled, target_lh, target_rh, feedback_lh, feedback_rh, error_lh, error_rh):
        """Actualizar labels de telemetría con datos extendidos y PID"""
        try:
            # Actualizar PWM (valores existentes)
            if hasattr(self, 'pin_states'):
                self.pin_states['pwm_lh'].set(str(pwm_lh))
                self.pin_states['pwm_rh'].set(str(pwm_rh))
            
            # Actualizar telemetría extendida si existe
            if hasattr(self, 'telemetry_vars'):
                # Actualizar RPM
                if 'rpm_lh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_lh'].set(f"{rpm_lh:.1f}")
                if 'rpm_rh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_rh'].set(f"{rpm_rh:.1f}")
                
                # Actualizar km/h
                if 'kmh_lh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_lh'].set(f"{kmh_lh:.2f}")
                if 'kmh_rh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_rh'].set(f"{kmh_rh:.2f}")
                
                # Actualizar pulsos
                if 'pulses_lh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_lh'].set(str(pulses_lh))
                if 'pulses_rh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_rh'].set(str(pulses_rh))
                
                # Actualizar datos PID
                if 'pid_enabled' in self.telemetry_vars:
                    self.telemetry_vars['pid_enabled'].set("Sí" if pid_enabled else "No")
                if 'target_lh' in self.telemetry_vars:
                    self.telemetry_vars['target_lh'].set(f"{target_lh:.1f}")
                if 'target_rh' in self.telemetry_vars:
                    self.telemetry_vars['target_rh'].set(f"{target_rh:.1f}")
                if 'feedback_lh' in self.telemetry_vars:
                    self.telemetry_vars['feedback_lh'].set(f"{feedback_lh:.2f}")
                if 'feedback_rh' in self.telemetry_vars:
                    self.telemetry_vars['feedback_rh'].set(f"{feedback_rh:.2f}")
                if 'error_lh' in self.telemetry_vars:
                    self.telemetry_vars['error_lh'].set(f"{error_lh:.2f}")
                if 'error_rh' in self.telemetry_vars:
                    self.telemetry_vars['error_rh'].set(f"{error_rh:.2f}")
                    
        except Exception as e:
            print(f"Error updating PID telemetry labels: {e}")

    def update_telemetry_labels_with_safety(self, pwm_lh, pwm_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh,
                                            pid_enabled, target_lh, target_rh, feedback_lh, feedback_rh, error_lh, error_rh, safety_stop):
        """Actualizar labels de telemetría con datos extendidos, PID y seguridad"""
        try:
            # Actualizar PWM (valores existentes)
            if hasattr(self, 'pin_states'):
                self.pin_states['pwm_lh'].set(str(pwm_lh))
                self.pin_states['pwm_rh'].set(str(pwm_rh))
            
            # Actualizar telemetría extendida si existe
            if hasattr(self, 'telemetry_vars'):
                # Actualizar RPM
                if 'rpm_lh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_lh'].set(f"{rpm_lh:.1f}")
                if 'rpm_rh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_rh'].set(f"{rpm_rh:.1f}")
                
                # Actualizar km/h
                if 'kmh_lh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_lh'].set(f"{kmh_lh:.2f}")
                if 'kmh_rh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_rh'].set(f"{kmh_rh:.2f}")
                
                # Actualizar pulsos
                if 'pulses_lh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_lh'].set(str(pulses_lh))
                if 'pulses_rh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_rh'].set(str(pulses_rh))
                
                # Actualizar datos PID
                if 'pid_enabled' in self.telemetry_vars:
                    self.telemetry_vars['pid_enabled'].set("Sí" if pid_enabled else "No")
                if 'target_lh' in self.telemetry_vars:
                    self.telemetry_vars['target_lh'].set(f"{target_lh:.1f}")
                if 'target_rh' in self.telemetry_vars:
                    self.telemetry_vars['target_rh'].set(f"{target_rh:.1f}")
                if 'feedback_lh' in self.telemetry_vars:
                    self.telemetry_vars['feedback_lh'].set(f"{feedback_lh:.2f}")
                if 'feedback_rh' in self.telemetry_vars:
                    self.telemetry_vars['feedback_rh'].set(f"{feedback_rh:.2f}")
                if 'error_lh' in self.telemetry_vars:
                    self.telemetry_vars['error_lh'].set(f"{error_lh:.2f}")
                if 'error_rh' in self.telemetry_vars:
                    self.telemetry_vars['error_rh'].set(f"{error_rh:.2f}")
                
                # Actualizar estado de seguridad
                if 'safety_stop' in self.telemetry_vars:
                    safety_text = "🚨 ACTIVO" if safety_stop else "✅ Normal"
                    self.telemetry_vars['safety_stop'].set(safety_text)
                    
        except Exception as e:
            print(f"Error updating safety telemetry labels: {e}")

    def update_telemetry_labels_with_pins(self, speed_lh, speed_rh, rpm_lh, rpm_rh, kmh_lh, kmh_rh, pulses_lh, pulses_rh,
                                         pid_enabled, target_lh, target_rh, feedback_lh, feedback_rh, error_lh, error_rh,
                                         enable_lh, enable_rh, dir_lh, dir_rh, open_loop_mode):
        """Actualizar labels de telemetría con estado de pines ENABLE y DIR"""
        try:
            # Actualizar SPEED (valores existentes)
            if hasattr(self, 'pin_states'):
                self.pin_states['speed_lh'].set(str(speed_lh))
                self.pin_states['speed_rh'].set(str(speed_rh))
            
            # Actualizar modo de control en la interfaz
            if open_loop_mode:
                self.control_mode.set("Lazo Abierto")
                self.open_loop_mode = True
                # Actualizar sliders con valores actuales
                if hasattr(self, 'analog_lh_slider'):
                    self.analog_lh_slider.set(speed_lh)
                if hasattr(self, 'analog_rh_slider'):
                    self.analog_rh_slider.set(speed_rh)
            else:
                self.control_mode.set("Lazo Cerrado")
                self.open_loop_mode = False
            
            # Actualizar telemetría extendida si existe
            if hasattr(self, 'telemetry_vars'):
                # Actualizar RPM
                if 'rpm_lh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_lh'].set(f"{rpm_lh:.1f}")
                if 'rpm_rh' in self.telemetry_vars:
                    self.telemetry_vars['rpm_rh'].set(f"{rpm_rh:.1f}")
                
                # Actualizar km/h
                if 'kmh_lh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_lh'].set(f"{kmh_lh:.2f}")
                if 'kmh_rh' in self.telemetry_vars:
                    self.telemetry_vars['kmh_rh'].set(f"{kmh_rh:.2f}")
                
                # Actualizar pulsos
                if 'pulses_lh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_lh'].set(str(pulses_lh))
                if 'pulses_rh' in self.telemetry_vars:
                    self.telemetry_vars['pulses_rh'].set(str(pulses_rh))
                
                # Actualizar datos PID
                if 'pid_enabled' in self.telemetry_vars:
                    self.telemetry_vars['pid_enabled'].set("Sí" if pid_enabled else "No")
                if 'target_lh' in self.telemetry_vars:
                    self.telemetry_vars['target_lh'].set(f"{target_lh:.1f}")
                if 'target_rh' in self.telemetry_vars:
                    self.telemetry_vars['target_rh'].set(f"{target_rh:.1f}")
                if 'feedback_lh' in self.telemetry_vars:
                    self.telemetry_vars['feedback_lh'].set(f"{feedback_lh:.2f}")
                if 'feedback_rh' in self.telemetry_vars:
                    self.telemetry_vars['feedback_rh'].set(f"{feedback_rh:.2f}")
                if 'error_lh' in self.telemetry_vars:
                    self.telemetry_vars['error_lh'].set(f"{error_lh:.2f}")
                if 'error_rh' in self.telemetry_vars:
                    self.telemetry_vars['error_rh'].set(f"{error_rh:.2f}")
                
                # **NUEVO: Actualizar estado de pines ENABLE y DIR**
                if 'enable_lh' in self.telemetry_vars:
                    enable_lh_text = "🟢 HIGH" if enable_lh else "🔴 LOW"
                    self.telemetry_vars['enable_lh'].set(enable_lh_text)
                if 'enable_rh' in self.telemetry_vars:
                    enable_rh_text = "🟢 HIGH" if enable_rh else "🔴 LOW"
                    self.telemetry_vars['enable_rh'].set(enable_rh_text)
                if 'dir_lh' in self.telemetry_vars:
                    dir_lh_text = "� HIGH" if dir_lh else "� LOW"
                    self.telemetry_vars['dir_lh'].set(dir_lh_text)
                if 'dir_rh' in self.telemetry_vars:
                    dir_rh_text = "� HIGH" if dir_rh else "� LOW"
                    self.telemetry_vars['dir_rh'].set(dir_rh_text)
                    
        except Exception as e:
            print(f"Error updating pin telemetry labels: {e}")

    def enable_pid(self):
        """Activar control PID"""
        try:
            target_lh = float(self.target_lh_entry.get())
            target_rh = float(self.target_rh_entry.get())
            command = f"PID_ON,{target_lh},{target_rh}"
            self.send_robot_command(command)
        except ValueError:
            print("Error: Valores de target inválidos")

    def disable_pid(self):
        """Desactivar control PID"""
        self.send_robot_command("PID_OFF")

    def set_pid_target(self):
        """Cambiar target del PID"""
        try:
            target_lh = float(self.target_lh_entry.get())
            target_rh = float(self.target_rh_entry.get())
            command = f"PID_TARGET,{target_lh},{target_rh}"
            self.send_robot_command(command)
        except ValueError:
            print("Error: Valores de target inválidos")

    def tune_pid(self):
        """Ajustar parámetros PID"""
        try:
            kp = float(self.kp_entry.get())
            ki = float(self.ki_entry.get())
            kd = float(self.kd_entry.get())
            command = f"PID_TUNE,{kp},{ki},{kd}"
            self.send_robot_command(command)
        except ValueError:
            print("Error: Valores de PID inválidos")

    def check_watchdog_status(self):
        """Verificar estado del sistema de seguridad"""
        self.send_robot_command("WATCHDOG_STATUS")

    def reset_safety_system(self):
        """Resetear sistema de seguridad manualmente"""
        self.send_robot_command("RESET_SAFETY")

    def on_closing(self):
        # Limpiar todo al cerrar
        self.keys_pressed.clear()
        self.clear_command_buffer()
        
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