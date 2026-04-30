import tkinter as tk
from tkinter import messagebox
import math
import time
from PIL import Image, ImageTk

class ResistanceMeasurementFrame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn
        self.configure(padx=20, pady=20)
        
        # Resistance measurement state
        self.resistance_state = False
        self.reading_resistance = False  # Flag to control continuous reading

        # Title
        title = tk.Label(self, text="Resistance Measurement", font=("Arial", 16, "bold"), bg="white")
        title.pack(pady=10)

        # Resistance toggle button
        self.resistance_button = tk.Button(self, text="Turn ON Resistance Measurement", font=("Arial", 12), width=28,
                                         command=self.toggle_resistance_measurement, bg="#27ae60", fg="white")
        self.resistance_button.pack(pady=10)

        # Resistance display label
        self.resistance_label = tk.Label(self, text="Measured Resistance: N/A", font=("Arial", 14), bg="white")
        self.resistance_label.pack(pady=20)
        try:
            image_path = "assets/resistance.jpg"  # Adjust path as needed
            image = Image.open(image_path)
            image = image.resize((300, 100), Image.Resampling.LANCZOS)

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

    def toggle_resistance_measurement(self):
        self.resistance_state = not self.resistance_state
        if self.resistance_state:
            # Turn ON resistance measurement
            command = "ARESON9B"  # Replace with your ON command
            response = self.send_command(command)
            if response is not None:  # Check if command was sent successfully
                self.resistance_button.config(text="Turn OFF Resistance Measurement", bg="#c0392b")
                self.reading_resistance = True
                self.read_resistance_continuous()
        else:
            # Turn OFF resistance measurement
            command = "ARESOFF1B"  # Replace with your OFF command
            response = self.send_command(command)
            if response is not None:  # Check if command was sent successfully
                self.resistance_button.config(text="Turn ON Resistance Measurement", bg="#27ae60")
                self.reading_resistance = False
                # Keep the last measured value visible (don't reset resistance label)

    def read_resistance_continuous(self):
        if not self.reading_resistance:
            return

        resistance_command = "READ_RESISTANCE"  # Replace with actual read command
        resistance = self.send_command(resistance_command)

        if resistance:
            print(f"Received resistance response: {resistance}")
            try:
                parsed_resistance = resistance.split(":")[-1].strip()
                float_resistance_kohm = float(parsed_resistance)
                float_resistance_ohm = float_resistance_kohm * 1000  # Convert kΩ to Ω

                if math.isinf(float_resistance_ohm):
                    display_text = "Measured Resistance: ∞ (Open Circuit)"
                else:
                    display_text = f"Measured Resistance: {float_resistance_ohm:.2f} Ω"

                self.last_valid_resistance = display_text  # Save last valid reading

            except ValueError:
                display_text = "Measured Resistance: Invalid format"

        else:
            # Use last valid value if available
            display_text = getattr(self, 'last_valid_resistance', "Measured Resistance: --")

        self.resistance_label.config(text=display_text)
        
        # Only continue if still reading
        if self.reading_resistance:
            self.after(1000, self.read_resistance_continuous)  # Call again after 1 second