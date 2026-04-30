import tkinter as tk
import threading
import serial
import time

class MAX30102Frame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn
        self.configure(padx=20, pady=20)

        title = tk.Label(self, text="MAX30102 Sensor (Heart Rate & SpO₂)", font=("Arial", 16, "bold"), bg="white")
        title.pack(pady=10)

        self.hr_label = tk.Label(self, text="Heart Rate: -- bpm", font=("Arial", 14), bg="white")
        self.hr_label.pack(pady=5)

        self.spo2_label = tk.Label(self, text="SpO₂: -- %", font=("Arial", 14), bg="white")
        self.spo2_label.pack(pady=5)

        self.status_label = tk.Label(self, text="", font=("Arial", 12, "italic"), bg="white", fg="red")
        self.status_label.pack(pady=5)

        self.max30102_state = False
        self.reading_thread = None
        self.keep_reading = False

        self.start_button = tk.Button(self, text="Start Reading", font=("Arial", 12), width=20,
                                      command=self.toggle_button, bg="#27ae60", fg="white")
        self.start_button.pack(pady=10)

    def send_command(self, command):
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write((command + "\n").encode())
                print(f"Sent: {command}")
            except Exception as e:
                print(f"Error sending command: {e}")
                self.update_status(f"Error: {str(e)}")
        else:
            print("Serial connection not available.")
            self.update_status("⚠️ Serial connection not available.")

# ... (omitting intermediate lines) ...

    # Create root window


    def toggle_button(self):
        self.max30102_state = not self.max30102_state
        if self.max30102_state:
            self.send_command("ASENSORON1B")
            self.start_button.config(text="Stop Reading", bg="#c0392b")
            self.keep_reading = True
            self.reading_thread = threading.Thread(target=self.read_sensor_data)
            self.reading_thread.daemon = True
            self.reading_thread.start()
        else:
            self.send_command("ASENSOROFF3B")
            self.start_button.config(text="Start Reading", bg="#27ae60")
            self.keep_reading = False
            self.update_status("")  # Clear status on stop

    def read_sensor_data(self):
        while self.keep_reading and self.serial_conn and self.serial_conn.is_open:
            try:
                if self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode().strip()
                    print(f"Received: {line}")

                    if "No finger detected" in line:
                        self.update_status("No finger detected. Please place your finger on the sensor.")
                    elif line.startswith("Heart:"):
                        hr_value = line.split(":")[1].strip().split()[0]
                        self.update_heart_rate(hr_value)
                    elif line.startswith("SpO2:"):
                        spo2_value = line.split(":")[1].strip()
                        self.update_spo2(spo2_value)
                        self.update_status("")  # Clear any error once valid reading received
                time.sleep(0.1)
            except Exception as e:
                print(f"Error reading from serial: {e}")
                break

    def update_heart_rate(self, hr_value):
        self.hr_label.after(0, lambda: self.hr_label.config(text=f"Heart Rate: {hr_value} bpm"))

    def update_spo2(self, spo2_value):
        self.spo2_label.after(0, lambda: self.spo2_label.config(text=f"SpO₂: {spo2_value} %"))

    def update_status(self, message):
        self.status_label.after(0, lambda: self.status_label.config(text=message))

if __name__ == "__main__":
    from serial.tools import list_ports
    import sys
    
    # Create root window
    root = tk.Tk()
    root.title("MAX30102 Sensor Standalone Test")
    root.geometry("500x350")

    # Try to find a likely serial port (Silicon Labs)
    selected_port = None
    ports = list(list_ports.comports())
    for p in ports:
        if "Silicon Labs" in p.description:
            selected_port = p.device
            break
    
    # If not found, just take the first one or None
    if not selected_port and ports:
        selected_port = ports[0].device
        
    print(f"Attempting to connect to: {selected_port}")
    
    ser_conn = None
    if selected_port:
        try:
            # Check if port is already in use by trying to open it
            # First, try to see if we can access it
            try:
                test_ser = serial.Serial(selected_port, 115200, timeout=1)
                test_ser.close()
                # If we got here, port is available, now open it properly
                ser_conn = serial.Serial(selected_port, 115200, timeout=1)
                time.sleep(1)  # Wait for device to initialize
                print(f"Connected to {selected_port}")
            except serial.SerialException as e:
                error_msg = str(e)
                if "PermissionError" in error_msg or "Access is denied" in error_msg or "could not open port" in error_msg.lower():
                    print(f"⚠️ Port {selected_port} is already in use by another application.")
                    print("   Please close other applications using this port (e.g., EasyDAQ main app)")
                    print("   or disconnect and reconnect the device.")
                else:
                    print(f"Failed to connect: {e}")
        except Exception as e:
            print(f"Failed to connect: {e}")
            print("   Make sure the device is connected and not in use by another program.")
    else:
        print("No serial port found. Please connect your device.")
            
    # Initialize Frame (even if connection failed, so user can see the UI)
    app = MAX30102Frame(root, ser_conn)
    app.pack(fill="both", expand=True)
    
    # Show warning if connection failed
    if not ser_conn:
        app.update_status("⚠️ Serial connection not available. Check port and try again.")

    root.mainloop()
