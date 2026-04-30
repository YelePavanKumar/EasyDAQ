import tkinter as tk
from tkinter import messagebox
import time
from PIL import Image, ImageTk

class VoltageMeasurementFrame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn  # Store the serial connection
        self.configure(padx=20, pady=20)
        
        # Voltage measurement state
        self.voltage_state = False
        self.reading_voltage = False  # Control flag for continuous reading

        # Title
        title = tk.Label(self, text="Voltage Measurement", font=("Arial", 16, "bold"), bg="white")
        title.pack(pady=10)

        # Voltage toggle button
        self.voltage_button = tk.Button(self, text="Turn ON Voltage Measurement", font=("Arial", 12), width=25,
                                      command=self.toggle_voltage_measurement, bg="#27ae60", fg="white")
        self.voltage_button.pack(pady=10)

        # Voltage display label
        self.voltage_label = tk.Label(self, text="Measured Voltage: N/A", font=("Arial", 14), bg="white")
        self.voltage_label.pack(pady=20)
        try:
            image_path = "assets/voltage.jpg"  # Adjust path as needed
            image = Image.open(image_path)
            image = image.resize((400, 130), Image.Resampling.LANCZOS)

            self.resistance_img = ImageTk.PhotoImage(image)
            
            # Display image below the resistance label
            self.image_label = tk.Label(self, image=self.resistance_img, bg="white")
            self.image_label.pack(pady=10)
        except Exception as e:
            print(f"Error loading image: {e}")
    def send_command(self, command):
        if self.serial_conn and self.serial_conn.is_open:
            print("serial connection is open")
            try:
                self.serial_conn.reset_input_buffer()  # Clear buffer
                self.serial_conn.write(command.encode())  # Send command
                print(f"Sent: {command}")
                time.sleep(0.5)  # Small delay
                response = self.serial_conn.read_all().decode().strip()  # Read all response
                print(f"Full response: {response}")
                return response
            except Exception as e:
                print(f"Error sending command: {e}")
                return None
        else:
            print("Serial connection not available.")
            return None

    def toggle_voltage_measurement(self):
        self.voltage_state = not self.voltage_state
        if self.voltage_state:
            # Turn ON voltage measurement
            command = "AVOLON4B"  # Example ON command
            response = self.send_command(command)
            if response is not None:  # Check if command was sent successfully
                self.voltage_button.config(text="Turn OFF Voltage Measurement", bg="#c0392b")
                self.reading_voltage = True
                self.read_voltage_continuous()
        else:
            # Turn OFF voltage measurement
            command = "AVOLOFF6B"  # Example OFF command
            response = self.send_command(command)
            if response is not None:  # Check if command was sent successfully
                self.voltage_button.config(text="Turn ON Voltage Measurement", bg="#27ae60")
                self.reading_voltage = False
                # Keep the last measured value visible (don't reset voltage label)

    def read_voltage_continuous(self):
        if not self.reading_voltage:
            return  # Exit if flag is off

        voltage_command = "READ_VOLTAGE"  # Replace with actual read command
        voltage = self.send_command(voltage_command)

        if voltage:
            try:
                parsed_voltage = voltage.split(":")[-1].strip()
                float_voltage = float(parsed_voltage)
                self.voltage_label.config(text=f"Measured Voltage: {float_voltage:.6f} V")
            except ValueError:
                self.voltage_label.config(text="Voltage: Invalid format")

        # Only continue if still reading
        if self.reading_voltage:
            self.after(1000, self.read_voltage_continuous)  # Repeat after 1000 ms (1 sec)