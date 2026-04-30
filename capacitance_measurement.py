import tkinter as tk
from tkinter import messagebox
import time
import math
from PIL import Image, ImageTk

class CapacitanceMeasurementFrame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn
        self.configure(padx=20, pady=20)
        
        # Capacitance measurement state
        self.capacitance_state = False
        self.reading_capacitance = False  # Flag to control continuous reading

        # Title
        title = tk.Label(self, text="Capacitance Measurement", font=("Arial", 16, "bold"), bg="white")
        title.pack(pady=10)

        # Capacitance toggle button
        self.capacitance_button = tk.Button(
            self, text="Turn ON Capacitance Measurement", font=("Arial", 12), width=28,
            command=self.toggle_capacitance_measurement, bg="#27ae60", fg="white"
        )
        self.capacitance_button.pack(pady=10)

        # Capacitance display label
        self.capacitance_label = tk.Label(self, text="Measured Capacitance: N/A", font=("Arial", 14), bg="white")
        self.capacitance_label.pack(pady=20)
        try:
            image_path = "assets/capacitance.jpg"  # Adjust path as needed
            image = Image.open(image_path)
            image = image.resize((400, 130), Image.Resampling.LANCZOS)

            self.resistance_img = ImageTk.PhotoImage(image)
            
            # Display image below the resistance label
            self.image_label = tk.Label(self, image=self.resistance_img, bg="white")
            self.image_label.pack(pady=10)
        except Exception as e:
            print(f"Error loading image: {e}")
    def send_command(self, command):
        try:
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.reset_input_buffer()
                self.serial_conn.write(command.encode())
                time.sleep(0.3)
                response = self.serial_conn.read_all().decode().strip()
                return response
            else:
                print("Serial connection not available.")
        except Exception as e:
            print(f"Error sending command: {e}")
            return None

    def toggle_capacitance_measurement(self):
        self.capacitance_state = not self.capacitance_state
        if self.capacitance_state:
            # Turn ON capacitance measurement
            command = "ACON6B"  # Replace with your ON command
            response = self.send_command(command)
            if response is not None:
                self.capacitance_button.config(text="Turn OFF Capacitance Measurement", bg="#c0392b")
                self.reading_capacitance = True
                self.read_capacitance_continuous()
        else:
            # Turn OFF capacitance measurement
            command = "ACOFF2B"  # Replace with your OFF command
            response = self.send_command(command)
            if response is not None:
                self.capacitance_button.config(text="Turn ON Capacitance Measurement", bg="#27ae60")
                self.reading_capacitance = False
                # Keep the last measured value visible

    def read_capacitance_continuous(self):
        if not self.reading_capacitance:
            return

        capacitance_command = "READ_CAPACITANCE"  # Replace with your actual read command
        response = self.send_command(capacitance_command)

        display_text = "Measured Capacitance: --"  # Default fallback

        if response:
            print(f"Received capacitance response:\n{response}")
            try:
                lines = response.splitlines()
                for line in reversed(lines):  # Search from last to first
                    line = line.strip()
                    if line.startswith("Capacitance:"):
                        value_str = line.split(":", 1)[1].strip().replace("uF", "").replace("~", "").strip()
                        try:
                            cap_value = float(value_str)
                            if cap_value < 0.001:
                                display_text = "Measured Capacitance: ~0.00 µF (Very Low or No Capacitor)"
                            else:
                                display_text = f"Measured Capacitance: {cap_value:.6f} µF"
                            self.last_valid_capacitance = display_text
                            break
                        except ValueError:
                            continue  # Skip if not a valid float
            except Exception as e:
                print(f"Parsing error: {e}")
                display_text = getattr(self, 'last_valid_capacitance', display_text)
        else:
            display_text = getattr(self, 'last_valid_capacitance', display_text)

        self.capacitance_label.config(text=display_text)

        if self.reading_capacitance:
            self.after(1000, self.read_capacitance_continuous)  # Schedule next reading

