import tkinter as tk

class DigitalIOFrame(tk.Frame):
    # print("d hi")
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn
        self.configure(padx=20, pady=20)

        # Title
        title = tk.Label(self, text="Digital I/O Control", font=("Arial", 16, "bold"), bg="white")
        title.pack(pady=10)

        # LED toggle
        self.led_state = False
        self.led_button = tk.Button(self, text="Turn ON LED", font=("Arial", 12), width=20,
                                    command=self.toggle_led, bg="#27ae60", fg="white")
        self.led_button.pack(pady=10)

        # RGB toggle
        self.rgb_state = False
        self.rgb_button = tk.Button(self, text="Turn ON RGB", font=("Arial", 12), width=20,
                                    command=self.toggle_rgb, bg="#2980b9", fg="white")
        self.rgb_button.pack(pady=10)

    def send_command(self, command):
        if self.serial_conn and self.serial_conn.is_open:
            print("serial connection is open")
            try:
                self.serial_conn.write((command).encode())
                print(f"Sent: {command}")
            except Exception as e:
                print(f"Error sending command: {e}")
        else:
            print("Serial connection not available.")

    def toggle_led(self):
        self.led_state = not self.led_state
        if self.led_state:
            self.send_command("AON1B")
            self.led_button.config(text="Turn OFF LED", bg="#c0392b")
        else:
            self.send_command("AOFF9B")
            self.led_button.config(text="Turn ON LED", bg="#27ae60")

    def toggle_rgb(self):
        self.rgb_state = not self.rgb_state
        if self.rgb_state:
            self.send_command("ALON7B")
            self.rgb_button.config(text="Turn OFF RGB", bg="#c0392b")
        else:
            self.send_command("ALOFF3B")
            self.rgb_button.config(text="Turn ON RGB", bg="#2980b9")
