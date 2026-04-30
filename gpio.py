import tkinter as tk
from tkinter import messagebox, ttk
import threading
import serial
import time
import queue

class GPIO(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="#f5f7fa")
        self.serial_conn = serial_conn
        self.configure(padx=25, pady=25)

        self.commands = {
            "ANI0_ON": "AMOD0ON9B", "ANI0_OFF": "AMOD0OFF7B",
            "ANI1_ON": "AMOD1ON8B", "ANI1_OFF": "AMOD1OFF6B",
            "ANI2_ON": "AMOD2ON7B", "ANI2_OFF": "AMOD2OFF9B",
            "ANI3_ON": "AMOD3ON6B", "ANI3_OFF": "AMOD3OFF8B",
            "ANI4_ON": "AMOD4ON5B", "ANI4_OFF": "AMOD4OFF1B",
            "ANI5_ON": "AMOD5ON4B", "ANI5_OFF": "AMOD5OFF0B",
            "DIGITAL_OUT1_ON": "AOD1ON9B", "DIGITAL_OUT1_OFF": "AOD1OFF7B",
            "DIGITAL_OUT2_ON": "AOD2ON6B", "DIGITAL_OUT2_OFF": "AOD2OFF8B",
            # GPIO1 commands
            "GPIO1_INPUT_ON": "AGPIO1IPON6B", "GPIO1_INPUT_OFF": "AGPIO1IPOFF8B",
            "GPIO1_OUTPUT_ON": "AGPIO1OPON2B", "GPIO1_OUTPUT_OFF": "AGPIO1OPOFF2B",
            # GPIO2 commands
            "GPIO2_INPUT_ON": "AGPIO2IPON9B", "GPIO2_INPUT_OFF": "AGPIO2IPOFF7B",
            "GPIO2_OUTPUT_ON": "AGPIO2OPON1B", "GPIO2_OUTPUT_OFF": "AGPIO2OPOFF5B",
            # GPIO3 commands
            "GPIO3_INPUT_ON": "AGPIO3IPON8B", "GPIO3_INPUT_OFF": "AGPIO3IPOFF6B",
            "GPIO3_OUTPUT_ON": "AGPIO3OPON0B", "GPIO3_OUTPUT_OFF": "AGPIO3OPOFF4B",
            # GPIO4 commands
            "GPIO4_INPUT_ON": "AGPIO4IPON1B", "GPIO4_INPUT_OFF": "AGPIO4IPOFF5B",
            "GPIO4_OUTPUT_ON": "AGPIO4OPON9B", "GPIO4_OUTPUT_OFF": "AGPIO4OPOFF7B",
            # GPIO5 commands
            "GPIO5_INPUT_ON": "AGPIO5IPON0B", "GPIO5_INPUT_OFF": "AGPIO5IPOFF4B",
            "GPIO5_OUTPUT_ON": "AGPIO5OPON8B", "GPIO5_OUTPUT_OFF": "AGPIO5OPOFF6B",
            # GPIO6 commands
            "GPIO6_INPUT_ON": "AGPIO6IPON3B", "GPIO6_INPUT_OFF": "AGPIO6IPOFF3B",
            "GPIO6_OUTPUT_ON": "AGPIO6OPON7B", "GPIO6_OUTPUT_OFF": "AGPIO6OPOFF9B",
            # GPIO7 commands
            "GPIO7_INPUT_ON": "AGPIO7IPON2B", "GPIO7_INPUT_OFF": "AGPIO7IPOFF2B",
            "GPIO7_OUTPUT_ON": "AGPIO7OPON6B", "GPIO7_OUTPUT_OFF": "AGPIO7OPOFF8B",
        }

        self.max30102_state = False
        self.keep_reading = False
        self.serial_queue = queue.Queue()
        
        # Store ADC values for each ANI channel
        self.ani_adc_values = {f"ANI{i}": 0 for i in range(6)}
        self.ani_labels = {}

        self.setup_ui()

        # Start serial reader thread and queue processor
        threading.Thread(target=self.read_from_serial, daemon=True).start()
        self.after(100, self.process_serial_queue)

    def setup_ui(self):
        tk.Label(self, text="GPIO's", font=("Arial", 14, "bold"), bg="white").pack(pady=5)

        command_frame = tk.LabelFrame(self, text="Device Commands", font=("Arial", 10, "bold"), bg="white", padx=5, pady=5)
        command_frame.pack(pady=5, fill="x")

        analog_frame = tk.Frame(command_frame, bg="white")
        analog_frame.pack(fill="x", pady=2)
        tk.Label(analog_frame, text="Analog:", font=("Arial", 8, "bold"), bg="white").pack(anchor="w")
        analog_buttons_frame = tk.Frame(analog_frame, bg="white")
        analog_buttons_frame.pack(fill="x", pady=1)

        for i in range(6):
            btn_frame = tk.Frame(analog_buttons_frame, bg="white")
            btn_frame.pack(side=tk.LEFT, padx=1)
            tk.Button(btn_frame, text=f"ANI{i} ON", font=("Arial", 7), width=7, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"ANI{idx}_ON"]),
                      bg="#3498db", fg="white", relief=tk.FLAT).pack(pady=0)
            tk.Button(btn_frame, text=f"ANI{i} OFF", font=("Arial", 7), width=7, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"ANI{idx}_OFF"]),
                      bg="#e74c3c", fg="white", relief=tk.FLAT).pack(pady=0)
        
        # ADC Values Display Frame
        # adc_frame = tk.LabelFrame(command_frame, text="ADC Values", font=("Arial", 10, "bold"), bg="white", padx=10, pady=10)
        # adc_frame.pack(fill="x", pady=5)
        # adc_display_frame = tk.Frame(adc_frame, bg="white")
        # adc_display_frame.pack(fill="x")
        
        # for i in range(6):
        #     ani_name = f"ANI{i}"
        #     label_frame = tk.Frame(adc_display_frame, bg="white")
        #     label_frame.pack(side=tk.LEFT, padx=5, pady=2)
        #     tk.Label(label_frame, text=f"{ani_name}:", font=("Arial", 9, "bold"), bg="white", fg="#2c3e50").pack(side=tk.LEFT, padx=2)
        #     adc_label = tk.Label(label_frame, text="---", font=("Courier", 9, "bold"), bg="#ecf0f1", fg="#e74c3c", width=6, relief=tk.SUNKEN, padx=3)
        #     adc_label.pack(side=tk.LEFT)
        #     self.ani_labels[ani_name] = adc_label

        digital_frame = tk.Frame(command_frame, bg="white")
        digital_frame.pack(fill="x", pady=2)
        tk.Label(digital_frame, text="Digital:", font=("Arial", 8, "bold"), bg="white").pack(anchor="w")
        digital_buttons_frame = tk.Frame(digital_frame, bg="white")
        digital_buttons_frame.pack(fill="x", pady=1)

        for i in range(1, 3):
            btn_frame = tk.Frame(digital_buttons_frame, bg="white")
            btn_frame.pack(side=tk.LEFT, padx=1)
            tk.Button(btn_frame, text=f"OUT{i} ON", font=("Arial", 7), width=7, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"DIGITAL_OUT{idx}_ON"]),
                      bg="#2ecc71", fg="white", relief=tk.FLAT).pack(pady=0)
            tk.Button(btn_frame, text=f"OUT{i} OFF", font=("Arial", 7), width=7, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"DIGITAL_OUT{idx}_OFF"]),
                      bg="#e74c3c", fg="white", relief=tk.FLAT).pack(pady=0)

        gpio_frame = tk.Frame(command_frame, bg="white")
        gpio_frame.pack(fill="x", pady=3)
        tk.Label(gpio_frame, text="GPIO Controls:", font=("Arial", 9, "bold"), bg="white").pack(anchor="w")
        
        gpio_buttons_frame = tk.Frame(gpio_frame, bg="white")
        gpio_buttons_frame.pack(fill="x", pady=2)

        for i in range(1, 8):
            btn_frame = tk.Frame(gpio_buttons_frame, bg="white")
            btn_frame.pack(side=tk.LEFT, padx=1)
            
            # Small label for GPIO number
            tk.Label(btn_frame, text=f"GPIO{i}", font=("Arial", 7), bg="white", fg="#2c3e50").pack()
            
            # INPUT buttons
            input_btn_frame = tk.Frame(btn_frame, bg="white")
            input_btn_frame.pack(pady=1)
            tk.Label(input_btn_frame, text="I:", font=("Arial", 7), bg="white", fg="#2c3e50", width=2).pack(side=tk.LEFT)
            tk.Button(input_btn_frame, text="ON", font=("Arial", 7), width=4, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"GPIO{idx}_INPUT_ON"]),
                      bg="#3498db", fg="white", relief=tk.FLAT).pack(side=tk.LEFT, padx=1)
            tk.Button(input_btn_frame, text="OFF", font=("Arial", 7), width=4, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"GPIO{idx}_INPUT_OFF"]),
                      bg="#e74c3c", fg="white", relief=tk.FLAT).pack(side=tk.LEFT, padx=1)
            
            # OUTPUT buttons
            output_btn_frame = tk.Frame(btn_frame, bg="white")
            output_btn_frame.pack(pady=1)
            tk.Label(output_btn_frame, text="O:", font=("Arial", 7), bg="white", fg="#2c3e50", width=2).pack(side=tk.LEFT)
            tk.Button(output_btn_frame, text="ON", font=("Arial", 7), width=4, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"GPIO{idx}_OUTPUT_ON"]),
                      bg="#2ecc71", fg="white", relief=tk.FLAT).pack(side=tk.LEFT, padx=1)
            tk.Button(output_btn_frame, text="OFF", font=("Arial", 7), width=4, height=1,
                      command=lambda idx=i: self.send_command_threaded(self.commands[f"GPIO{idx}_OUTPUT_OFF"]),
                      bg="#e74c3c", fg="white", relief=tk.FLAT).pack(side=tk.LEFT, padx=1)

        response_frame = tk.LabelFrame(self, text="Serial Response", font=("Arial", 12, "bold"), bg="white", padx=10, pady=10)
        response_frame.pack(pady=10, fill="both", expand=True)

        text_frame = tk.Frame(response_frame, bg="white")
        text_frame.pack(fill="both", expand=True)
        self.response_text = tk.Text(text_frame, height=8, font=("Courier", 9), bg="#f8f9fa", fg="#2c3e50", wrap=tk.WORD)
        scrollbar = tk.Scrollbar(text_frame, orient="vertical", command=self.response_text.yview)
        self.response_text.configure(yscrollcommand=scrollbar.set)
        self.response_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        tk.Button(response_frame, text="Clear Response", font=("Arial", 10),
                  command=self.clear_response, bg="#95a5a6", fg="white").pack(pady=5)

    def send_command_threaded(self, command):
        threading.Thread(target=self.send_command, args=(command,), daemon=True).start()

    def send_command(self, command):
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write(command.encode())
                self.log_response(f"SENT: {command}")
            except Exception as e:
                self.log_response(f"ERROR: {e}")
        else:
            self.log_response("ERROR: Serial connection not available")

    def read_from_serial(self):
        while True:
            try:
                if self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode(errors='ignore').strip()
                    if line:
                        self.serial_queue.put(line)
                time.sleep(0.01)
            except Exception as e:
                self.serial_queue.put(f"ERROR: {e}")
                break

    def process_serial_queue(self):
        while not self.serial_queue.empty():
            line = self.serial_queue.get()
            self.log_response(f"RECV: {line}")
            
            # Parse ADC values: "Raw adc value[ANI0]:543"
            if "Raw adc value" in line and "[" in line and "]:" in line:
                try:
                    # Extract channel name and value
                    # Format: "Raw adc value[ANI0]:543"
                    start_idx = line.find("[")
                    end_idx = line.find("]:")
                    if start_idx != -1 and end_idx != -1:
                        channel = line[start_idx + 1:end_idx]  # e.g., "ANI0"
                        value_str = line[end_idx + 2:].strip()  # e.g., "543"
                        adc_value = int(value_str)
                        
                        # Update stored value and display
                        if channel in self.ani_adc_values:
                            self.ani_adc_values[channel] = adc_value
                            if channel in self.ani_labels:
                                self.ani_labels[channel].config(text=str(adc_value))
                                print(f"Updated {channel}: {adc_value}")
                except (ValueError, IndexError) as e:
                    print(f"Error parsing ADC value: {line}, Error: {e}")
            
            if line.startswith("HR:"):
                hr_value = line.split(":")[1]
                self.update_heart_rate(hr_value)
        self.after(100, self.process_serial_queue)

    # def toggle_sensor(self):
    #     self.max30102_state = not self.max30102_state
    #     if self.max30102_state:
    #         self.send_command_threaded(self.commands["SENSOR_ON"])
    #         self.start_button.config(text="Stop Reading", bg="#c0392b")
    #     else:
    #         self.send_command_threaded(self.commands["SENSOR_OFF"])
    #         self.start_button.config(text="Start Reading", bg="#27ae60")

    # def update_heart_rate(self, hr_value):
    #     self.hr_label.config(text=f"Heart Rate: {hr_value} bpm")

    def log_response(self, message):
        timestamp = time.strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {message}"
        print(formatted)
        self.response_text.after(0, lambda: self._update_response_text(formatted + "\n"))

    def _update_response_text(self, message):
        self.response_text.insert(tk.END, message)
        self.response_text.see(tk.END)

    def clear_response(self):
        self.response_text.delete(1.0, tk.END)
