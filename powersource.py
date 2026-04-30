import tkinter as tk
from tkinter import messagebox
import time

class PowerSupplyController(tk.Frame):
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent)
        self.serial_conn = serial_conn
        self.configure(bg="white")

        tk.Label(self, text="Power Source Control", font=("Arial", 14, "bold"), bg="white").pack(pady=10)

        # Power ON Button
        self.power_on_btn = tk.Button(self, text="Turn ON Power Source", bg="#27ae60", fg="white",
                                      font=("Arial", 12, "bold"), command=self.turn_on_power)
        self.power_on_btn.pack(pady=10)

        # Channel input
        tk.Label(self, text="Enter Channel (0 = A, 1 = B):", bg="white").pack()
        self.channel_input = tk.Entry(self, font=("Arial", 12))
        self.channel_input.pack()

        # Voltage input
        tk.Label(self, text="Enter Voltage:", bg="white").pack()
        self.voltage_input = tk.Entry(self, font=("Arial", 12))
        self.voltage_input.bind("<KeyRelease>", self.on_voltage_entry_change)

        self.voltage_input.pack()

        # Voltage bar (Scale)
        tk.Label(self, text="Voltage Bar (-5V to +5V):", bg="white").pack(pady=(10, 0))
        self.voltage_scale = tk.Scale(self, from_=-5.0, to=5.0, resolution=0.1, orient=tk.HORIZONTAL,
                                      length=300, bg="white", command=self.on_scale_change)
        self.voltage_scale.pack()

        # Set Voltage Button
        self.set_voltage_btn = tk.Button(self, text="Set Voltage", bg="#2980b9", fg="white",
                                         font=("Arial", 12, "bold"), command=self.set_voltage)
        self.set_voltage_btn.pack(pady=10)

    def on_scale_change(self, value):
        """Update text entry when slider is moved"""
        self.voltage_input.delete(0, tk.END)
        self.voltage_input.insert(0, value)
    def on_voltage_entry_change(self, event=None):
        """Update voltage bar when the user types in voltage entry"""
        try:
            value = float(self.voltage_input.get())
            if -5.0 <= value <= 5.0:
                self.voltage_scale.set(value)
        except ValueError:
            pass

    def turn_on_power(self):
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write(b"APOWERON4B\n")
                time.sleep(0.1)
                response = self.serial_conn.readall().decode().strip()
                print(f"Power ON Response: {response}")
                messagebox.showinfo("Success", "Power Source Turned ON!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to send command: {e}")
        else:
            messagebox.showwarning("Warning", "Serial connection not available.")

    def set_voltage(self):
        channel = self.channel_input.get().strip()
        voltage = self.voltage_input.get().strip()

        if channel not in ("0", "1"):
            messagebox.showerror("Error", "Channel must be 0 (A) or 1 (B)")
            return

        try:
            voltage_value = float(voltage)
            if not -5 <= voltage_value <= 5:
                messagebox.showerror("Error", "Voltage should be between -5 to 5")
                return
        except ValueError:
            messagebox.showerror("Error", "Invalid voltage value. Enter a number.")
            return

        # Update the voltage bar when voltage is set
        self.voltage_scale.set(voltage_value)

        v_out = ((voltage_value + 5) / 10) * 4095
        v_out = v_out / 1000

        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write(b"VSET\n")
                time.sleep(0.01)
                self.serial_conn.readall()

                time.sleep(0.01)
                self.serial_conn.write(f"{channel}\n".encode())
                time.sleep(0.01)
                self.serial_conn.readall()

                time.sleep(0.01)
                self.serial_conn.write(f"{v_out}\n".encode())
                time.sleep(0.01)
                response = self.serial_conn.readall().decode().strip()
                print("Response:", response)

                # 🔴 LED control based on voltage value
                if voltage_value > 0:
                    self.serial_conn.write(b"AON1B\n")   # Turn ON LED
                else:
                    self.serial_conn.write(b"AOFF9B\n")  # Turn OFF LED

                voltage_readback = None
                for line in response.splitlines():
                    if line.strip().startswith("Voltage"):
                        voltage_readback = line.strip().split("to")[-1].strip()
                        break

                if voltage_readback:
                    voltage_float = float(voltage_readback.split()[0])
                    voltage_float = round(voltage_float * 1000, 1)
                    messagebox.showinfo("Success", f"Voltage {voltage_float} mV set on Channel {channel}")
                else:
                    messagebox.showinfo("Success", f"Voltage set on Channel {channel}")
            except Exception as e:
                messagebox.showerror("Error", f"Voltage set failed: {e}")
        else:
            messagebox.showwarning("Warning", "Serial connection not available.")

