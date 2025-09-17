import tkinter as tk
from tkinter import ttk, font
import serial
import serial.tools.list_ports
import threading
import time
import math

class MotorControlGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Control de Robot Diferencial - Bluetooth")
        self.root.geometry("700x800")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # --- Variables de Estado ---
        self.serial_port = None
        self.is_connected = False
        self.reading_thread = None
        self.operation_mode = tk.StringVar(value="Offline")
        self.wheel_diameter_cm = 22.0
        
        # --- Variable para controlar SPEED de avance ---
        self.forward_speed = 0  # SPEED inicial SEGURO - empieza en 0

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
        style = ttk.Style()
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10))
        style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"))
        style.configure("Header.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Stop.TButton", foreground="red", font=("Segoe UI", 10, "bold"))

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

        self.create_pin_status_table(main_frame)
        self.update_ui_for_mode()
        self.refresh_ports()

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
        ttk.Radiobutton(frame, text="Offline", variable=self.operation_mode, value="Offline", command=self.update_ui_for_mode).pack(side="left", expand=True)
        ttk.Radiobutton(frame, text="Online", variable=self.operation_mode, value="Online", command=self.update_ui_for_mode).pack(side="left", expand=True)

    def create_control_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Controles del Robot", padding="10")
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        
        # Controles de avance con PWM variable
        forward_frame = ttk.Frame(frame)
        forward_frame.pack(fill="x", pady=2)
        ttk.Button(forward_frame, text="▲+\nAvanzar+", command=lambda: self.send_robot_command("FORWARD+")).pack(side="left", fill="x", expand=True, padx=(0,2))
        ttk.Button(forward_frame, text="▲-\nAvanzar-", command=lambda: self.send_robot_command("FORWARD-")).pack(side="right", fill="x", expand=True, padx=(2,0))
        
        # Mostrar PWM actual de avance
        self.forward_pwm_label = ttk.Label(frame, text=f"SPEED Avance: {self.forward_speed}")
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

    def create_telemetry_widgets(self, parent):
        frame = ttk.LabelFrame(parent, text="Telemetría", padding="10")
        frame.grid(row=0, column=1, sticky="nsew")
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=1)
        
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

    def create_pin_status_table(self, parent):
        frame = ttk.LabelFrame(parent, text="Estado Lógico de Pines (Comandos)", padding="10")
        frame.pack(fill="x", pady=(10, 0))
        
        headers = ["Pin", "Motor LH", "Motor RH"]
        for i, header in enumerate(headers):
            ttk.Label(frame, text=header, font=font.Font(weight="bold")).grid(row=0, column=i, padx=5, pady=2)
        
        pins = ["PWM", "DIR", "STOP", "BRAKE"]
        for i, pin in enumerate(pins):
            ttk.Label(frame, text=pin).grid(row=i+1, column=0, padx=5, pady=2, sticky="w")
        
        for i, pin in enumerate(['pwm_lh', 'dir_lh', 'stop_lh', 'brake_lh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=i+1, column=1, padx=5, pady=2)
        
        for i, pin in enumerate(['pwm_rh', 'dir_rh', 'stop_rh', 'brake_rh']):
            ttk.Label(frame, textvariable=self.pin_states[pin]).grid(row=i+1, column=2, padx=5, pady=2)

    def update_pin_status_table(self, command, speed=0):
        # Reset all states
        self.pin_states['pwm_lh'].set("0"); self.pin_states['pwm_rh'].set("0")
        self.pin_states['stop_lh'].set("HIGH"); self.pin_states['stop_rh'].set("HIGH")
        self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
        
        dir_lh_logic = "LOW" if not self.invert_dir_lh.get() else "HIGH"
        dir_rh_logic = "HIGH" if not self.invert_dir_rh.get() else "LOW"
        
        if command in ["FORWARD", "FORWARD+", "FORWARD-"]:
            self.pin_states['pwm_lh'].set(str(self.forward_pwm)); self.pin_states['pwm_rh'].set(str(self.forward_pwm))
            self.pin_states['dir_lh'].set(dir_lh_logic); self.pin_states['dir_rh'].set(dir_rh_logic)
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "BACKWARD":
            self.pin_states['pwm_lh'].set(str(speed)); self.pin_states['pwm_rh'].set(str(speed))
            self.pin_states['dir_lh'].set("HIGH" if not self.invert_dir_lh.get() else "LOW")
            self.pin_states['dir_rh'].set("LOW" if not self.invert_dir_rh.get() else "HIGH")
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "LEFT":
            self.pin_states['pwm_lh'].set(str(speed//2)); self.pin_states['pwm_rh'].set(str(speed))
            self.pin_states['dir_lh'].set("HIGH" if not self.invert_dir_lh.get() else "LOW")
            self.pin_states['dir_rh'].set(dir_rh_logic)
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "RIGHT":
            self.pin_states['pwm_lh'].set(str(speed)); self.pin_states['pwm_rh'].set(str(speed//2))
            self.pin_states['dir_lh'].set(dir_lh_logic)
            self.pin_states['dir_rh'].set("LOW" if not self.invert_dir_rh.get() else "HIGH")
            self.pin_states['brake_lh'].set("LOW"); self.pin_states['brake_rh'].set("LOW")
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
        elif command == "STOP":
            self.pin_states['stop_lh'].set("LOW"); self.pin_states['stop_rh'].set("LOW")
            self.pin_states['brake_lh'].set("HIGH"); self.pin_states['brake_rh'].set("HIGH")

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
            print(f"Intentando conectar a {port} a {baud_rate} baudios...")

            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3)
            
            # Test connection with multiple PING attempts
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            
            success = False
            for attempt in range(3):
                print(f"Intento {attempt + 1}: Enviando PING...")
                self.serial_port.write(b"PING\n")
                time.sleep(0.2)  # Give Arduino time to process
                
                # Read multiple lines to find READY response
                for _ in range(5):  # Try reading up to 5 lines
                    if self.serial_port.in_waiting > 0:
                        response = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                        print(f"Respuesta recibida: '{response}'")
                        
                        if response == "READY":
                            success = True
                            break
                        elif response.startswith("DATA,"):
                            print("Recibiendo datos de telemetría - Arduino funcionando")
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
                print(f"Éxito: Conectado a {port}")
                self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
                self.reading_thread.start()
            else:
                self.connection_status.set(f"Estado: Sin respuesta READY válida de {port}")
                print(f"Fallo: No se recibió READY después de 3 intentos")
                self.serial_port.close()

        except serial.SerialException as e:
            error_msg = str(e)
            if "Access is denied" in error_msg:
                error_msg = f"Acceso denegado a {port}. ¿Otro programa lo usa?"
            
            self.connection_status.set(f"Estado: {error_msg}")
            print(f"Error al conectar a {port}: {e}")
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
            print(f"Conexión directa a {port} a {baud_rate} baudios...")

            self.serial_port = serial.Serial(port, int(baud_rate), timeout=3)
            
            # Conexión directa sin PING
            self.is_connected = True
            self.connect_button.config(text="Desconectar")
            self.force_connect_button.config(text="Desconectar")
            self.connection_status.set(f"Estado: Conectado directamente a {port}")
            print(f"Éxito: Conectado directamente a {port}")
            self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.reading_thread.start()

        except serial.SerialException as e:
            error_msg = str(e)
            if "Access is denied" in error_msg:
                error_msg = f"Acceso denegado a {port}. ¿Otro programa lo usa?"
            
            self.connection_status.set(f"Estado: {error_msg}")
            print(f"Error al conectar a {port}: {e}")
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()

    def disconnect(self):
        self.is_connected = False
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        self.connect_button.config(text="Conectar")
        self.force_connect_button.config(text="Conectar Directo")
        self.connection_status.set("Estado: Desconectado")
        print("Desconectado.")
        self.update_ui_for_mode()

    def send_robot_command(self, command):
        speed = int(self.turn_speed_slider.get())
        
        # Manejar comandos de SPEED variable para avanzar con incrementos de 2
        if command == "FORWARD+":
            self.forward_speed = min(255, self.forward_speed + 2)  # Incrementar de 2 en 2
            # Garantizar que la velocidad inicial nunca sea mayor de 5
            if self.forward_speed <= 5:
                self.forward_speed = min(5, self.forward_speed)
            self.forward_pwm_label.config(text=f"SPEED Avance: {self.forward_speed}")
            command = "FORWARD"  # Enviar FORWARD al Arduino
        elif command == "FORWARD-":
            self.forward_speed = max(0, self.forward_speed - 2)  # Decrementar de 2 en 2
            self.forward_pwm_label.config(text=f"SPEED Avance: {self.forward_speed}")
            command = "FORWARD"  # Enviar FORWARD al Arduino
        
        self.update_pin_status_table(command, speed)
        
        if self.operation_mode.get() == "Online" and self.is_connected:
            try:
                if command in ["LEFT", "RIGHT", "BACKWARD"]:
                    full_command = f"{command},{speed}\n"
                elif command == "FORWARD":
                    # Enviar FORWARD con SPEED específico
                    full_command = f"{command},{self.forward_speed}\n"
                else:
                    full_command = f"{command}\n"
                
                self.serial_port.write(full_command.encode('utf-8'))
                print(f"Comando enviado: {full_command.strip()}")
            except Exception as e:
                print(f"Error enviando comando: {e}")

    def send_inversion_command(self, motor):
        state = 1 if (self.invert_dir_lh.get() if motor == 'L' else self.invert_dir_rh.get()) else 0
        if self.operation_mode.get() == "Online" and self.is_connected:
            try:
                command = f"INVERT,{motor},{state}\n"
                self.serial_port.write(command.encode('utf-8'))
                print(f"Comando de inversión enviado: {command.strip()}")
            except Exception as e:
                print(f"Error enviando comando de inversión: {e}")

    def read_serial_data(self):
        while self.is_connected:
            try:
                if self.serial_port and self.serial_port.in_waiting:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("DATA,"):
                        parts = line.split(',')
                        if len(parts) >= 4:  # Arduino sends DATA,pwm_lh,pwm_rh,0,0
                            try:
                                _, pwm_lh, pwm_rh, pulses_lh = parts[:4]
                                pulses_rh = parts[4] if len(parts) > 4 else "0"
                                
                                # Update telemetry display AND pin states
                                self.telemetry_vars['rpm_lh'].set(f"{int(pwm_lh)}")
                                self.telemetry_vars['rpm_rh'].set(f"{int(pwm_rh)}")
                                self.telemetry_vars['pulses_lh'].set(f"{int(pulses_lh)}")
                                self.telemetry_vars['pulses_rh'].set(f"{int(pulses_rh)}")
                                
                                # IMPORTANTE: También actualizar los estados de pin para mostrar en GUI
                                self.pin_states['pwm_lh'].set(pwm_lh)
                                self.pin_states['pwm_rh'].set(pwm_rh)
                                
                                # Calculate speed estimate
                                circumference_m = (self.wheel_diameter_cm / 100.0) * math.pi
                                rpm_lh_val = int(pwm_lh) * 2  # Simple PWM to RPM approximation
                                rpm_rh_val = int(pwm_rh) * 2
                                speed_lh = (rpm_lh_val / 60.0) * circumference_m
                                speed_rh = (rpm_rh_val / 60.0) * circumference_m
                                
                                self.telemetry_vars['speed_lh'].set(f"{speed_lh:.2f}")
                                self.telemetry_vars['speed_rh'].set(f"{speed_rh:.2f}")
                                
                                print(f"Telemetría GUI actualizada: PWM LH={pwm_lh}, RH={pwm_rh}")
                            except ValueError as e:
                                print(f"Error parseando DATA: {e}")
                                pass
                    elif ',' in line and len(line.split(',')) >= 4:
                        # Handle telemetry data without "DATA," prefix
                        parts = line.split(',')
                        if len(parts) >= 4:
                            try:
                                pwm_lh, pwm_rh, pulses_lh, pulses_rh = parts[:4]
                                # Validate that these are numbers
                                int(pwm_lh), int(pwm_rh), int(pulses_lh), int(pulses_rh)
                                
                                self.telemetry_vars['rpm_lh'].set(f"{int(pwm_lh)}")
                                self.telemetry_vars['rpm_rh'].set(f"{int(pwm_rh)}")
                                self.telemetry_vars['pulses_lh'].set(f"{int(pulses_lh)}")
                                self.telemetry_vars['pulses_rh'].set(f"{int(pulses_rh)}")
                                
                                # IMPORTANTE: También actualizar los estados de pin
                                self.pin_states['pwm_lh'].set(pwm_lh)
                                self.pin_states['pwm_rh'].set(pwm_rh)
                                
                                # Calculate speed estimate
                                circumference_m = (self.wheel_diameter_cm / 100.0) * math.pi
                                rpm_lh_val = int(pwm_lh) * 255 / 60
                                rpm_rh_val = int(pwm_rh) * 255 / 60
                                speed_lh = (rpm_lh_val / 60.0) * circumference_m
                                speed_rh = (rpm_rh_val / 60.0) * circumference_m
                                
                                self.telemetry_vars['speed_lh'].set(f"{speed_lh:.2f}")
                                self.telemetry_vars['speed_rh'].set(f"{speed_rh:.2f}")
                                
                                print(f"Telemetría actualizada: LH={pwm_lh}, RH={pwm_rh}")
                            except ValueError:
                                pass
                    else:
                        print(f"Datos recibidos: {line}")
                    
                    # Force GUI update to ensure telemetry displays immediately
                    self.root.update_idletasks()
                time.sleep(0.01)
            except (serial.SerialException, TypeError, ValueError):
                if self.is_connected: 
                    self.disconnect()
                break

    def update_ui_for_mode(self):
        is_offline = self.operation_mode.get() == "Offline"
        for var in self.telemetry_vars.values():
            var.set("N/A" if is_offline else "0.00")
        if is_offline and self.is_connected:
            self.disconnect()
        
        new_state = "disabled" if is_offline else "normal"
        self.connect_button.config(state=new_state)
        self.force_connect_button.config(state=new_state)
        self.refresh_button.config(state=new_state)
        
        combo_state = "disabled" if is_offline else "readonly"
        self.port_combobox.config(state=combo_state)
        self.baud_rate_combobox.config(state=combo_state)

    def on_closing(self):
        if self.is_connected:
            self.send_robot_command("STOP")
            time.sleep(0.1)
            self.disconnect()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MotorControlGUI(root)
    root.mainloop()