import tkinter as tk
import threading
import serial  # You must have pyserial installed
import time
import re

class WaterSensorFrame(tk.Frame):
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent)
        self.serial_conn = serial_conn
        
        self.level_percent = 0
        self.canvas_width = 100
        self.canvas_height = 300

        self.canvas = tk.Canvas(self, width=self.canvas_width, height=self.canvas_height, bg='lightblue')
        self.canvas.pack(padx=20, pady=20)

        self.canvas.create_rectangle(30, 10, 70, self.canvas_height - 10, outline='blue', width=3)
        self.water_fill = self.canvas.create_rectangle(31, self.canvas_height - 10, 69, self.canvas_height - 10, fill='blue')

        self.label = tk.Label(self, text="Water Level: 0%", font=('Arial', 14))
        self.label.pack(pady=10)

        self._start_serial_read_thread()

    def _start_serial_read_thread(self):
        def read_serial():
            pattern = re.compile(r"Raw adc value\[ANI0\]:(\d+)")
            while True:
                try:
                    if self.serial_conn and self.serial_conn.is_open and self.serial_conn.in_waiting:
                        line = self.serial_conn.readline().decode(errors='ignore').strip()
                        if line:
                            # print(f"DEBUG: Received: {line}")  # Optional debug print
                            match = pattern.search(line)
                            if match:
                                adc_value = int(match.group(1))
                                self.update_level(adc_value)
                    time.sleep(0.05)
                except Exception as e:
                    print(f"Serial read error: {e}")
                    time.sleep(1)

        thread = threading.Thread(target=read_serial, daemon=True)
        thread.start()

    def update_level(self, adc_value):
        # Convert ADC value (0-1023) to percentage 0-100
        percent = max(0, min(100, int((adc_value / 1023) * 100)))
        self.level_percent = percent
        
        # Update canvas in main thread
        self.after(0, self._update_canvas)

    def _update_canvas(self):
        fill_height = (self.level_percent / 100) * (self.canvas_height - 20)
        y1 = self.canvas_height - 10 - fill_height
        self.canvas.coords(self.water_fill, 31, y1, 69, self.canvas_height - 10)
        self.label.config(text=f"Water Level: {self.level_percent}%")

# if __name__ == "__main__":
#     root = tk.Tk()
#     root.title("Water Level Indicator - Serial ADC")

#     # Open your serial port here
#     # Replace 'COM15' with your port, set baudrate as needed
#     try:
#         ser = serial.Serial('COM15', 115200, timeout=1)
#     except Exception as e:
#         print(f"Error opening serial port: {e}")
#         ser = None

#     indicator = WaterLevelIndicator(root, serial_conn=ser)
#     indicator.pack()

#     root.mainloop()
