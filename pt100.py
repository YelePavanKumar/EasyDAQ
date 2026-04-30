import tkinter as tk
from tkinter import ttk
import threading
import time
import re

# ANIO → Voltage → Resistance → Temperature conversion
def convert_to_temp(anio_value):
    voltage = (anio_value / 1023.0) * 3.3  # Vout
    try:
        temperature = (200 * voltage - 330) / (1.2705 - 0.385 * voltage)
        return voltage, temperature
    except ZeroDivisionError:
        return voltage, float('inf')  # Or return None or an error value


class PT100GUI(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn

        self.selected_channel = 0

        self.anio_value = tk.StringVar(value="--")
        self.voltage_value = tk.StringVar(value="--")
        self.temp_value = tk.StringVar(value="--")

        self.reading = False
        self.read_thread = None

        # Label
        ttk.Label(self, text="Select ANI Channel:").pack(pady=5)

        # Frame for channel buttons
        btn_frame = tk.Frame(self, bg="white")
        btn_frame.pack(pady=5)

        self.channel_buttons = []
        for i in range(6):
            btn = tk.Button(
                btn_frame,
                text=f"ANI{i}",
                width=6,
                relief="raised",
                command=lambda ch=i: self.select_channel(ch)
            )
            btn.grid(row=0, column=i, padx=3)
            self.channel_buttons.append(btn)

        self.select_channel(0)  # default select ANI0

        # Control buttons
        ttk.Button(self, text="Turn ON Channel", command=self.turn_on).pack(pady=5)
        ttk.Button(self, text="Turn OFF Channel", command=self.turn_off).pack(pady=5)
        ttk.Button(self, text="Read ANIO Value (Single)", command=self.read_anio_single).pack(pady=5)

        # Output labels
        ttk.Label(self, text="ANIO Value:").pack()
        ttk.Label(self, textvariable=self.anio_value).pack()

        ttk.Label(self, text="Voltage (V):").pack()
        ttk.Label(self, textvariable=self.voltage_value).pack()

        ttk.Label(self, text="Temperature (°C):").pack()
        ttk.Label(self, textvariable=self.temp_value).pack()

    def select_channel(self, ch):
        self.selected_channel = ch
        for i, btn in enumerate(self.channel_buttons):
            if i == ch:
                btn.config(relief="sunken", bg="#0078D7", fg="white")
            else:
                btn.config(relief="raised", bg="SystemButtonFace", fg="black")

    def send_command(self, command):
        try:
            self.serial_conn.write((command + '\n').encode())
            time.sleep(0.1)
        except Exception as e:
            print("Serial error:", e)

    def turn_on(self):
        ch = self.selected_channel
        commands = ['AMOD0ON9B', 'AMOD1ON8B', 'AMOD2ON7B', 'AMOD3ON6B', 'AMOD4ON5B', 'AMOD5ON4B']
        self.send_command(commands[ch])

        if not self.reading:
            self.reading = True
            self.read_thread = threading.Thread(target=self.read_anio_worker, daemon=True)
            self.read_thread.start()

    def turn_off(self):
        ch = self.selected_channel
        commands = ['AMOD0OFF7B', 'AMOD1OFF6B', 'AMOD2OFF9B', 'AMOD3OFF8B', 'AMOD4OFF1B', 'AMOD5OFF0B']
        self.send_command(commands[ch])

        # Stop reading thread
        self.reading = False
        # Reset display
        # self.anio_value.set("--")
        # self.voltage_value.set("--")
        # self.temp_value.set("--")

    def read_anio_worker(self):
        selected_ch = self.selected_channel
        while self.reading:
            try:
                # Clear any pending data in the buffer
                self.serial_conn.flushInput()
                
                # Send ANIO command to request data
                self.serial_conn.write(b'ANIO\n')
                self.serial_conn.flush()  # Ensure command is sent
                
                # Small delay to let the board process the command
                time.sleep(0.1)
                
                # Read multiple lines as the board might send multiple channel data
                lines_read = 0
                max_lines = 10  # Prevent infinite loop
                
                while lines_read < max_lines and self.reading:
                    try:
                        # Set a shorter timeout for individual reads
                        self.serial_conn.timeout = 0.5
                        line = self.serial_conn.readline().decode(errors="ignore").strip()
                        
                        if not line:  # No more data
                            break
                            
                        print(f"Received line: {line}")  # <-- DEBUG PRINT here
                        lines_read += 1
                        
                        # Look for the pattern in the line
                        match = re.search(r"Raw adc value\[ANI(\d)\]:(\d+)", line)
                        if match:
                            ch = int(match.group(1))
                            if ch == selected_ch:
                                anio = int(match.group(2))
                                voltage, temperature = convert_to_temp(anio)

                                # Use after() to safely update GUI from thread
                                self.after(0, self.update_display, anio, voltage, temperature)
                                break  # Found our channel, exit inner loop
                    except Exception as read_error:
                        print(f"Line read error: {read_error}")
                        break
                
            except Exception as e:
                print("Read error:", e)
                self.after(0, self.update_display_error)
                break
            
            time.sleep(0.5)  # Wait 0.5 seconds between readings for faster updates

    def update_display(self, anio, voltage, temperature):
        """Update display values - called from main thread"""
        self.anio_value.set(str(anio))
        self.voltage_value.set(f"{voltage:.2f} V")
        self.temp_value.set(f"{temperature:.2f} °C")

    def update_display_error(self):
        """Update display with error - called from main thread"""
        self.anio_value.set("Error")
        self.voltage_value.set("--")
        self.temp_value.set("--")

    def read_anio_single(self):
        try:
            self.serial_conn.write(b'ANIO\n')
            self.serial_conn.timeout = 1  # 1 second timeout
            line = self.serial_conn.readline().decode(errors="ignore").strip()
            print(f"Single read line: {line}")  # <-- DEBUG PRINT here
            
            if line:
                match = re.search(r"Raw adc value\[ANI(\d)\]:(\d+)", line)
                if match:
                    anio = int(match.group(2))
                    voltage, temperature = convert_to_temp(anio)

                    self.anio_value.set(str(anio))
                    self.voltage_value.set(f"{voltage:.2f} V")
                    self.temp_value.set(f"{temperature:.2f} °C")
        except Exception as e:
            print("Read error:", e)
            self.anio_value.set("Error")
            self.voltage_value.set("--")
            self.temp_value.set("--")