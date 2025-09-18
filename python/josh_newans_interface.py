#!/usr/bin/env python3
"""
🤖 JOSH NEWANS MOTOR CONTROL - Python Interface
===============================================
Interface compatible with Josh Newans motor control protocol
but maintaining current GUI design and functionality.

Commands used:
- 'o <PWM1> <PWM2>' : Set raw PWM speeds
- 'r' : Reset motors  
- 'p' : Ping test
- 'b' : Get baudrate

Hardware: Arduino Uno + ZS-X11H Driver
Author: Adapted for motor_interface_v4 project
"""

import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import time
import queue
from collections import deque

class JoshNewansMotorInterface:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🤖 Josh Newans Motor Control Interface")
        self.root.geometry("800x600")
        
        # Serial connection variables
        self.serial_port = None
        self.is_connected = False
        self.reading_thread = None
        self.data_queue = queue.Queue()
        
        # Motor control variables (Josh Newans style)
        self.left_pwm = tk.IntVar(value=0)
        self.right_pwm = tk.IntVar(value=0)
        self.max_pwm = 255
        
        # Safety and control
        self.auto_send = tk.BooleanVar(value=True)
        self.last_command_time = 0
        self.command_interval = 0.1  # 100ms between commands
        
        # Telemetry tracking
        self.telemetry_data = {}
        self.data_lock = threading.Lock()
        
        self.setup_ui()
        self.start_data_processor()
        
    def setup_ui(self):
        """Setup the user interface"""
        
        # Main notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Tab 1: Motor Control
        self.setup_motor_control_tab(notebook)
        
        # Tab 2: Connection & Settings
        self.setup_connection_tab(notebook)
        
        # Tab 3: Log & Telemetry
        self.setup_log_tab(notebook)
        
    def setup_motor_control_tab(self, notebook):
        """Setup motor control tab"""
        motor_frame = ttk.Frame(notebook)
        notebook.add(motor_frame, text="🎮 Motor Control")
        
        # Connection status
        status_frame = ttk.LabelFrame(motor_frame, text="📡 Connection Status", padding="10")
        status_frame.pack(fill="x", padx=10, pady=5)
        
        self.connection_status = tk.StringVar(value="❌ Disconnected")
        ttk.Label(status_frame, textvariable=self.connection_status, font=("Arial", 12, "bold")).pack()
        
        # Quick connect button
        ttk.Button(status_frame, text="🔌 Quick Connect COM12", 
                  command=self.quick_connect).pack(pady=5)
        
        # Josh Newans Motor Control
        control_frame = ttk.LabelFrame(motor_frame, text="⚡ Josh Newans PWM Control", padding="10")
        control_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Left Motor Control
        left_frame = ttk.LabelFrame(control_frame, text="🔄 Left Motor (PWM Pin 9)", padding="10")
        left_frame.pack(fill="x", pady=5)
        
        ttk.Label(left_frame, text="PWM Value (-255 to 255):").pack(anchor="w")
        self.left_scale = tk.Scale(left_frame, from_=-255, to=255, orient="horizontal",
                                  variable=self.left_pwm, command=self.on_motor_change)
        self.left_scale.pack(fill="x", pady=5)
        
        left_buttons = ttk.Frame(left_frame)
        left_buttons.pack(fill="x", pady=5)
        ttk.Button(left_buttons, text="🛑 Stop", command=lambda: self.set_motor_pwm('left', 0)).pack(side="left", padx=2)
        ttk.Button(left_buttons, text="⬆️ +50", command=lambda: self.adjust_motor('left', 50)).pack(side="left", padx=2)
        ttk.Button(left_buttons, text="⬇️ -50", command=lambda: self.adjust_motor('left', -50)).pack(side="left", padx=2)
        ttk.Button(left_buttons, text="🧪 Test 100", command=lambda: self.set_motor_pwm('left', 100)).pack(side="left", padx=2)
        
        # Right Motor Control
        right_frame = ttk.LabelFrame(control_frame, text="🔄 Right Motor (PWM Pin 6)", padding="10")
        right_frame.pack(fill="x", pady=5)
        
        ttk.Label(right_frame, text="PWM Value (-255 to 255):").pack(anchor="w")
        self.right_scale = tk.Scale(right_frame, from_=-255, to=255, orient="horizontal",
                                   variable=self.right_pwm, command=self.on_motor_change)
        self.right_scale.pack(fill="x", pady=5)
        
        right_buttons = ttk.Frame(right_frame)
        right_buttons.pack(fill="x", pady=5)
        ttk.Button(right_buttons, text="🛑 Stop", command=lambda: self.set_motor_pwm('right', 0)).pack(side="left", padx=2)
        ttk.Button(right_buttons, text="⬆️ +50", command=lambda: self.adjust_motor('right', 50)).pack(side="left", padx=2)
        ttk.Button(right_buttons, text="⬇️ -50", command=lambda: self.adjust_motor('right', -50)).pack(side="left", padx=2)
        ttk.Button(right_buttons, text="🧪 Test 100", command=lambda: self.set_motor_pwm('right', 100)).pack(side="left", padx=2)
        
        # Combined Control
        combined_frame = ttk.LabelFrame(control_frame, text="🎮 Combined Control", padding="10")
        combined_frame.pack(fill="x", pady=5)
        
        combined_buttons = ttk.Frame(combined_frame)
        combined_buttons.pack(fill="x", pady=5)
        
        ttk.Button(combined_buttons, text="🛑 STOP ALL", command=self.stop_all_motors, 
                  style="Accent.TButton").pack(side="left", padx=5)
        ttk.Button(combined_buttons, text="⬆️ Forward", command=lambda: self.set_both_motors(100, 100)).pack(side="left", padx=5)
        ttk.Button(combined_buttons, text="⬇️ Backward", command=lambda: self.set_both_motors(-100, -100)).pack(side="left", padx=5)
        ttk.Button(combined_buttons, text="⬅️ Turn Left", command=lambda: self.set_both_motors(-50, 50)).pack(side="left", padx=5)
        ttk.Button(combined_buttons, text="➡️ Turn Right", command=lambda: self.set_both_motors(50, -50)).pack(side="left", padx=5)
        
        # Auto-send option
        ttk.Checkbutton(combined_frame, text="🔄 Auto-send commands", 
                       variable=self.auto_send).pack(anchor="w", pady=5)
        
        # Manual command entry
        command_frame = ttk.LabelFrame(control_frame, text="⌨️ Manual Commands (Josh Newans Protocol)", padding="10")
        command_frame.pack(fill="x", pady=5)
        
        cmd_entry_frame = ttk.Frame(command_frame)
        cmd_entry_frame.pack(fill="x", pady=5)
        
        ttk.Label(cmd_entry_frame, text="Command:").pack(side="left", padx=5)
        self.command_entry = ttk.Entry(cmd_entry_frame, width=30)
        self.command_entry.pack(side="left", padx=5, fill="x", expand=True)
        ttk.Button(cmd_entry_frame, text="📤 Send", command=self.send_manual_command).pack(side="left", padx=5)
        
        # Quick commands
        quick_cmd_frame = ttk.Frame(command_frame)
        quick_cmd_frame.pack(fill="x", pady=5)
        
        ttk.Button(quick_cmd_frame, text="📡 Ping", command=lambda: self.send_command("p")).pack(side="left", padx=2)
        ttk.Button(quick_cmd_frame, text="🔄 Reset", command=lambda: self.send_command("r")).pack(side="left", padx=2)
        ttk.Button(quick_cmd_frame, text="📊 Baudrate", command=lambda: self.send_command("b")).pack(side="left", padx=2)
        ttk.Button(quick_cmd_frame, text="🧪 Test o 100 100", command=lambda: self.send_command("o 100 100")).pack(side="left", padx=2)
        
    def setup_connection_tab(self, notebook):
        """Setup connection and settings tab"""
        conn_frame = ttk.Frame(notebook)
        notebook.add(conn_frame, text="🔌 Connection")
        
        # Port selection
        port_frame = ttk.LabelFrame(conn_frame, text="📍 Serial Port Selection", padding="10")
        port_frame.pack(fill="x", padx=10, pady=5)
        
        port_select_frame = ttk.Frame(port_frame)
        port_select_frame.pack(fill="x", pady=5)
        
        ttk.Label(port_select_frame, text="Port:").pack(side="left", padx=5)
        self.port_var = tk.StringVar(value="COM12")
        self.port_combo = ttk.Combobox(port_select_frame, textvariable=self.port_var, width=15)
        self.port_combo.pack(side="left", padx=5)
        
        ttk.Button(port_select_frame, text="🔍 Scan", command=self.scan_ports).pack(side="left", padx=5)
        
        # Connection controls
        conn_buttons = ttk.Frame(port_frame)
        conn_buttons.pack(fill="x", pady=10)
        
        self.connect_button = ttk.Button(conn_buttons, text="🔌 Connect", command=self.toggle_connection)
        self.connect_button.pack(side="left", padx=5)
        
        ttk.Button(conn_buttons, text="🧪 Test Connection", command=self.test_connection).pack(side="left", padx=5)
        ttk.Button(conn_buttons, text="📡 Send Ping", command=self.ping_test).pack(side="left", padx=5)
        
        # Settings
        settings_frame = ttk.LabelFrame(conn_frame, text="⚙️ Josh Newans Protocol Settings", padding="10")
        settings_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(settings_frame, text="✅ Baudrate: 38400 (Josh Newans compatible)").pack(anchor="w", pady=2)
        ttk.Label(settings_frame, text="✅ Command Format: Single letter + arguments").pack(anchor="w", pady=2)
        ttk.Label(settings_frame, text="✅ Terminator: Carriage Return (CR)").pack(anchor="w", pady=2)
        ttk.Label(settings_frame, text="✅ Auto-stop: 2 seconds (safety feature)").pack(anchor="w", pady=2)
        
    def setup_log_tab(self, notebook):
        """Setup log and telemetry tab"""
        log_frame = ttk.Frame(notebook)
        notebook.add(log_frame, text="📝 Log & Telemetry")
        
        # Telemetry display
        telemetry_frame = ttk.LabelFrame(log_frame, text="📊 Real-time Telemetry", padding="10")
        telemetry_frame.pack(fill="x", padx=10, pady=5)
        
        self.telemetry_labels = {}
        for key, label in [("left_pwm", "Left PWM"), ("right_pwm", "Right PWM"), 
                          ("timestamp", "Timestamp"), ("status", "Status")]:
            frame = ttk.Frame(telemetry_frame)
            frame.pack(fill="x", pady=2)
            ttk.Label(frame, text=f"{label}:", width=15).pack(side="left")
            self.telemetry_labels[key] = ttk.Label(frame, text="N/A", foreground="blue")
            self.telemetry_labels[key].pack(side="left", padx=10)
        
        # Log display
        log_display_frame = ttk.LabelFrame(log_frame, text="📄 Communication Log", padding="10")
        log_display_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Log text with scrollbar
        log_container = ttk.Frame(log_display_frame)
        log_container.pack(fill="both", expand=True)
        
        self.log_text = tk.Text(log_container, height=15, wrap="word")
        log_scrollbar = ttk.Scrollbar(log_container, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scrollbar.pack(side="right", fill="y")
        
        # Log controls
        log_controls = ttk.Frame(log_display_frame)
        log_controls.pack(fill="x", pady=5)
        
        ttk.Button(log_controls, text="🗑️ Clear Log", command=self.clear_log).pack(side="left", padx=5)
        ttk.Button(log_controls, text="💾 Save Log", command=self.save_log).pack(side="left", padx=5)
        
    def scan_ports(self):
        """Scan for available serial ports"""
        ports = serial.tools.list_ports.comports()
        port_list = [port.device for port in ports]
        self.port_combo['values'] = port_list
        
        # Auto-select COM12 if available
        if "COM12" in port_list:
            self.port_var.set("COM12")
        elif port_list:
            self.port_var.set(port_list[0])
            
        self.log_message(f"📍 Found ports: {port_list}")
        
    def quick_connect(self):
        """Quick connect to COM12"""
        self.port_var.set("COM12")
        if not self.is_connected:
            self.connect()
            
    def toggle_connection(self):
        """Toggle serial connection"""
        if self.is_connected:
            self.disconnect()
        else:
            self.connect()
            
    def connect(self):
        """Connect to serial port"""
        port = self.port_var.get()
        try:
            self.log_message(f"🔌 Connecting to {port} @ 38400...")
            
            self.serial_port = serial.Serial(
                port=port,
                baudrate=38400,  # Josh Newans compatible
                timeout=2,
                write_timeout=2
            )
            
            # Clear buffers
            self.serial_port.flushInput()
            self.serial_port.flushOutput()
            time.sleep(0.5)
            
            self.is_connected = True
            self.connect_button.config(text="🔌 Disconnect")
            self.connection_status.set("✅ Connected to " + port)
            
            # Start reading thread
            self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.reading_thread.start()
            
            self.log_message(f"✅ Connected to {port}")
            
            # Send initial ping
            self.ping_test()
            
        except Exception as e:
            self.log_message(f"❌ Connection failed: {e}")
            messagebox.showerror("Connection Error", f"Failed to connect to {port}:\\n{e}")
            
    def disconnect(self):
        """Disconnect from serial port"""
        try:
            self.is_connected = False
            
            if self.serial_port and self.serial_port.is_open:
                # Send stop command before disconnecting
                self.send_command("r")
                time.sleep(0.1)
                self.serial_port.close()
                
            self.connect_button.config(text="🔌 Connect")
            self.connection_status.set("❌ Disconnected")
            self.log_message("❌ Disconnected")
            
        except Exception as e:
            self.log_message(f"⚠️ Error during disconnect: {e}")
            
    def read_serial_data(self):
        """Read data from serial port in background thread"""
        while self.is_connected and self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.data_queue.put(('received', line))
            except Exception as e:
                self.data_queue.put(('error', str(e)))
                break
            time.sleep(0.05)
            
    def start_data_processor(self):
        """Start processing data from queue"""
        self.process_data_queue()
        
    def process_data_queue(self):
        """Process data from the queue"""
        try:
            while not self.data_queue.empty():
                data_type, data = self.data_queue.get_nowait()
                
                if data_type == 'received':
                    self.process_received_data(data)
                elif data_type == 'error':
                    self.log_message(f"❌ Serial error: {data}")
                    
        except queue.Empty:
            pass
            
        # Schedule next processing
        self.root.after(50, self.process_data_queue)
        
    def process_received_data(self, data):
        """Process received data from Arduino"""
        self.log_message(f"📥 RX: {data}")
        
        # Parse Josh Newans telemetry format: DATA,left_pwm,right_pwm,timestamp,status
        if data.startswith("DATA,"):
            try:
                parts = data.split(',')
                if len(parts) >= 5:
                    with self.data_lock:
                        self.telemetry_data['left_pwm'] = parts[1]
                        self.telemetry_data['right_pwm'] = parts[2]
                        self.telemetry_data['timestamp'] = parts[3]
                        self.telemetry_data['status'] = parts[4]
                    self.update_telemetry_display()
            except Exception as e:
                self.log_message(f"⚠️ Telemetry parse error: {e}")
                
    def update_telemetry_display(self):
        """Update telemetry display"""
        try:
            with self.data_lock:
                for key, label in self.telemetry_labels.items():
                    if key in self.telemetry_data:
                        label.config(text=self.telemetry_data[key])
        except Exception as e:
            self.log_message(f"⚠️ Display update error: {e}")
            
    def send_command(self, command):
        """Send command to Arduino using Josh Newans protocol"""
        if not self.is_connected or not self.serial_port:
            self.log_message("❌ Not connected")
            return False
            
        try:
            # Josh Newans protocol uses carriage return terminator
            cmd_bytes = f"{command}\\r".encode('utf-8')
            self.serial_port.write(cmd_bytes)
            self.serial_port.flush()
            
            self.log_message(f"📤 TX: {command}")
            return True
            
        except Exception as e:
            self.log_message(f"❌ Send error: {e}")
            return False
            
    def send_manual_command(self):
        """Send manually entered command"""
        command = self.command_entry.get().strip()
        if command:
            self.send_command(command)
            self.command_entry.delete(0, tk.END)
            
    def ping_test(self):
        """Send ping command"""
        self.send_command("p")
        
    def test_connection(self):
        """Test connection with multiple commands"""
        if not self.is_connected:
            self.log_message("❌ Not connected - cannot test")
            return
            
        self.log_message("🧪 Starting connection test...")
        
        # Test sequence
        test_commands = ["p", "b", "r"]
        for cmd in test_commands:
            self.send_command(cmd)
            time.sleep(0.5)
            
    def on_motor_change(self, value=None):
        """Handle motor slider changes"""
        if self.auto_send.get():
            self.send_motor_command()
            
    def send_motor_command(self):
        """Send motor PWM command in Josh Newans format"""
        left = self.left_pwm.get()
        right = self.right_pwm.get()
        
        # Josh Newans format: o <LEFT_PWM> <RIGHT_PWM>
        command = f"o {left} {right}"
        self.send_command(command)
        
    def set_motor_pwm(self, motor, value):
        """Set individual motor PWM"""
        if motor == 'left':
            self.left_pwm.set(value)
        elif motor == 'right':
            self.right_pwm.set(value)
            
        if self.auto_send.get():
            self.send_motor_command()
            
    def adjust_motor(self, motor, delta):
        """Adjust motor PWM by delta"""
        if motor == 'left':
            new_value = max(-255, min(255, self.left_pwm.get() + delta))
            self.left_pwm.set(new_value)
        elif motor == 'right':
            new_value = max(-255, min(255, self.right_pwm.get() + delta))
            self.right_pwm.set(new_value)
            
        if self.auto_send.get():
            self.send_motor_command()
            
    def set_both_motors(self, left_value, right_value):
        """Set both motors to specified values"""
        self.left_pwm.set(left_value)
        self.right_pwm.set(right_value)
        
        if self.auto_send.get():
            self.send_motor_command()
            
    def stop_all_motors(self):
        """Emergency stop all motors"""
        self.left_pwm.set(0)
        self.right_pwm.set(0)
        self.send_command("r")  # Josh Newans reset command
        
    def log_message(self, message):
        """Add message to log"""
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
        # Limit log size
        lines = int(self.log_text.index(tk.END).split('.')[0])
        if lines > 1000:
            self.log_text.delete('1.0', '100.0')
            
        print(log_entry.strip())
        
    def clear_log(self):
        """Clear the log display"""
        self.log_text.delete('1.0', tk.END)
        self.log_message("📄 Log cleared")
        
    def save_log(self):
        """Save log to file"""
        try:
            from tkinter import filedialog
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if filename:
                with open(filename, 'w') as f:
                    f.write(self.log_text.get('1.0', tk.END))
                self.log_message(f"💾 Log saved to {filename}")
        except Exception as e:
            self.log_message(f"❌ Save error: {e}")
            
    def run(self):
        """Run the application"""
        try:
            self.log_message("🚀 Josh Newans Motor Control Interface Started")
            self.log_message("📋 Protocol: Josh Newans compatible")
            self.log_message("⚡ Commands: o (PWM), r (reset), p (ping), b (baudrate)")
            self.log_message("🔧 Hardware: Pin 9 (Left), Pin 6 (Right)")
            
            # Auto-scan ports on startup
            self.scan_ports()
            
            self.root.mainloop()
            
        except KeyboardInterrupt:
            self.log_message("🛑 Keyboard interrupt")
        except Exception as e:
            self.log_message(f"❌ Fatal error: {e}")
        finally:
            if self.is_connected:
                self.disconnect()
            self.log_message("👋 Application terminated")

if __name__ == "__main__":
    app = JoshNewansMotorInterface()
    app.run()