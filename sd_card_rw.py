import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import serial
import time

class SDCardRWFrame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="#e9ecef")
        self.serial_conn = serial_conn
        
        self._build_ui()
        self._start_read_thread()

    def _build_ui(self):
        # Title
        tk.Label(self, text="💾 SD Card Control Panel", font=("Segoe UI", 18, "bold"), bg="#e9ecef", fg="#343a40").pack(pady=(20, 10))

        # Input Section
        input_frame = tk.Frame(self, bg="#e9ecef")
        input_frame.pack(pady=5)
        
        tk.Label(input_frame, text="Enter data:", bg="#e9ecef", font=("Segoe UI", 12)).pack(side="left", padx=(0,5))
        
        self.input_entry = tk.Entry(input_frame, width=45, font=("Consolas", 11), relief="solid", bd=1)
        self.input_entry.pack(side="left", ipady=4)

        # Button Section
        btn_frame = tk.Frame(self, bg="#e9ecef")
        btn_frame.pack(pady=15)

        self.write_btn = tk.Button(
            btn_frame, text="✍ Write", font=("Segoe UI", 11, "bold"), bg="#0d6efd", fg="white",
            activebackground="#0b5ed7", activeforeground="white", relief="flat", padx=10, pady=5,
            command=self.send_write
        )
        self.write_btn.grid(row=0, column=0, padx=8)

        self.read_btn = tk.Button(
            btn_frame, text="📖 Read", font=("Segoe UI", 11, "bold"), bg="#198754", fg="white",
            activebackground="#157347", activeforeground="white", relief="flat", padx=10, pady=5,
            command=self.send_read
        )
        self.read_btn.grid(row=0, column=1, padx=8)

        self.switch_off_btn = tk.Button(
            btn_frame, text="⏻ Switch Off", font=("Segoe UI", 11, "bold"), bg="#dc3545", fg="white",
            activebackground="#bb2d3b", activeforeground="white", relief="flat", padx=10, pady=5,
            command=self.send_switch_off
        )
        self.switch_off_btn.grid(row=0, column=2, padx=8)

        # Response area
        self.response_area = scrolledtext.ScrolledText(self, width=70, height=15, font=("Consolas", 10), relief="solid", bd=1, state='disabled')
        self.response_area.pack(padx=20, pady=(10, 20))

    def send_write(self):
        data = self.input_entry.get().strip()
        if not data:
            messagebox.showwarning("Warning", "Please enter data for write.")
            return
        self._send_command(f"ASD3B {data}")

    def send_read(self):
        data = self.input_entry.get().strip()
        if not data:
            messagebox.showwarning("Warning", "Please enter data for read.")
            return
        self._send_command(f"ASD3B {data}")

    def send_switch_off(self):
        self._send_command("ASDOFF8B")

    def _send_command(self, cmd):
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write((cmd + '\n').encode())
                self._log_message(f"[Sent] {cmd}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to send command: {e}")
        else:
            messagebox.showwarning("Warning", "Serial port is not connected.")

    def _start_read_thread(self):
        def read_serial():
            buffer = ""
            while True:
                try:
                    if self.serial_conn and self.serial_conn.is_open and self.serial_conn.in_waiting:
                        buffer += self.serial_conn.read(self.serial_conn.in_waiting).decode(errors='ignore')
                        lines = buffer.split('\n')
                        buffer = lines[-1]  # Save last partial line (if any)
                        for line in lines[:-1]:
                            clean_line = line.strip()
                            if clean_line:
                                self._log_message(f"[Received] {clean_line}")

                                # Optional: react to switch-off response
                                if "SD card interactive mode stopped" in clean_line:
                                    messagebox.showinfo("Info", "✅ SD card interactive mode stopped.")
                                elif "Serial port COM" in clean_line and "closed" in clean_line:
                                    messagebox.showwarning("Serial", f"⚠️ {clean_line}")
                    time.sleep(0.1)
                except Exception as e:
                    print("Serial Read Error:", e)

        thread = threading.Thread(target=read_serial, daemon=True)
        thread.start()

    def _log_message(self, msg):
        self.response_area.config(state='normal')
        self.response_area.insert(tk.END, msg + "\n")
        self.response_area.see(tk.END)
        self.response_area.config(state='disabled')
