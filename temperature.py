import tkinter as tk
import serial
import threading
import time
import re

class TemperatureSensorFrame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="#fff8f0", padx=20, pady=20)
        self.serial_conn = serial_conn

        self.temp_value = tk.StringVar(value="-- °C")
        self.anio_active = False

        # GUI Labels
        tk.Label(self, text="🌡️ Temperature Sensor (ANI0)", font=("Segoe UI", 18, "bold"), bg="#fff8f0").pack(pady=10)
        tk.Label(self, textvariable=self.temp_value, font=("Consolas", 24), fg="#e53935", bg="#fff8f0").pack(pady=20)

        self._start_serial_thread()

    def _start_serial_thread(self):
        def read_serial():
            adc_pattern = re.compile(r"Raw adc value\[ANI0\]:(\d+)")
            ani0_start_pattern = re.compile(r"checking ANI0", re.IGNORECASE)

            while True:
                try:
                    if self.serial_conn and self.serial_conn.is_open and self.serial_conn.in_waiting:
                        line = self.serial_conn.readline().decode(errors='ignore').strip()
                        print(f"[RECV] {line}")

                        # Start detection
                        if ani0_start_pattern.search(line):
                            self.anio_active = True

                        # ADC value parsing
                        if self.anio_active:
                            match = adc_pattern.search(line)
                            if match:
                                adc = int(match.group(1))
                                temp_c = round(adc * (500 / 1023), 2)  # Adjust for your sensor
                                self.temp_value.set(f"{temp_c} °C")

                    time.sleep(0.05)
                except Exception as e:
                    print(f"Serial Read Error: {e}")
                    time.sleep(1)

        thread = threading.Thread(target=read_serial, daemon=True)
        thread.start()
