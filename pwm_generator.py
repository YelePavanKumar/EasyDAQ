import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import re

class PWMSignalFrame(tk.Frame):
    def __init__(self, parent, serial_conn):
        super().__init__(parent, bg="white")
        self.serial_conn = serial_conn

        self.plotting_started = False
        self.curr_wave_type = "square"  # Default wave type for simulation
        self.sim_index = 0
        self.sampling_rate = 100000  # 100 kHz virtual sampling rate

        # Parameters
        self.voltage_var = tk.DoubleVar(value=5.0)  # Peak-to-Peak Amplitude
        self.freq_var = tk.DoubleVar(value=1000.0)
        self.time_ms_var = tk.DoubleVar(value=1.0) # Period in ms
        self.offset_var = tk.DoubleVar(value=0.0)
        self.delay_var = tk.DoubleVar(value=0.0) # 0 to 100% phase delay
        self.updating_params = False

        # Traces for bidirectional updates
        self.freq_var.trace_add("write", self.on_freq_change)
        self.time_ms_var.trace_add("write", self.on_time_change)

        # Create scrollable canvas
        self.canvas_scroll = tk.Canvas(self, bg="white", highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas_scroll.yview)
        self.scrollable_frame = tk.Frame(self.canvas_scroll, bg="white")
        
        self.canvas_window = self.canvas_scroll.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas_scroll.configure(yscrollcommand=self.scrollbar.set)
        
        # Make canvas window expand to fill canvas width and update scroll region
        def configure_scroll_region(event=None):
            if event and event.widget == self.canvas_scroll:
                # Canvas was resized, update window width
                canvas_width = event.width
                self.canvas_scroll.itemconfig(self.canvas_window, width=canvas_width)
            # Update scroll region
            self.canvas_scroll.configure(scrollregion=self.canvas_scroll.bbox("all"))
        
        self.scrollable_frame.bind("<Configure>", configure_scroll_region)
        self.canvas_scroll.bind("<Configure>", configure_scroll_region)
        
        # Pack canvas and scrollbar
        self.canvas_scroll.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel to canvas (only when hovering over canvas)
        self.canvas_scroll.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas_scroll.bind("<Enter>", lambda e: self.canvas_scroll.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas_scroll.bind("<Leave>", lambda e: self.canvas_scroll.unbind_all("<MouseWheel>"))
        
        # Use scrollable_frame as the container for all content
        content_frame = self.scrollable_frame
        content_frame.configure(padx=20, pady=20)

        # Title
        title = tk.Label(content_frame, text="PWM Generator", font=("Arial", 18, "bold"), bg="white", fg="#333")
        title.pack(pady=(10, 10))

        # Control Panel - Row 0
        control_panel = tk.Frame(content_frame, bg="white")
        control_panel.pack(pady=5)

        # Voltage Input (Amplitude)
        tk.Label(control_panel, text="Amplitude (0-5V):", bg="white", font=("Arial", 10)).grid(row=0, column=0, padx=5)
        self.voltage_entry = tk.Scale(control_panel, from_=0, to=5.0, resolution=0.1, orient="horizontal", variable=self.voltage_var, bg="white", length=120)
        self.voltage_entry.grid(row=0, column=1, padx=5)

        # Offset Input
        tk.Label(control_panel, text="Offset (0-5V):", bg="white", font=("Arial", 10)).grid(row=0, column=2, padx=5)
        self.offset_entry = tk.Scale(control_panel, from_=0, to=5.0, resolution=0.1, orient="horizontal", variable=self.offset_var, bg="white", length=120)
        self.offset_entry.grid(row=0, column=3, padx=5)

        # Delay Input
        tk.Label(control_panel, text="Delay (0-100%):", bg="white", font=("Arial", 10)).grid(row=0, column=4, padx=5)
        self.delay_entry = tk.Scale(control_panel, from_=0, to=100.0, resolution=1, orient="horizontal", variable=self.delay_var, bg="white", length=120)
        self.delay_entry.grid(row=0, column=5, padx=5)

        # Control Panel - Row 1
        control_panel2 = tk.Frame(content_frame, bg="white")
        control_panel2.pack(pady=5)

        # Frequency Input
        tk.Label(control_panel2, text="Frequency (Hz):", bg="white", font=("Arial", 10)).grid(row=0, column=0, padx=5)
        self.freq_entry = tk.Entry(control_panel2, textvariable=self.freq_var, font=("Arial", 10), width=10)
        self.freq_entry.grid(row=0, column=1, padx=5)

        # Time Period Input (Manual Edit)
        tk.Label(control_panel2, text="Time Period (ms):", bg="white", font=("Arial", 10)).grid(row=0, column=2, padx=5)
        self.time_entry = tk.Entry(control_panel2, textvariable=self.time_ms_var, font=("Arial", 10), width=10)
        self.time_entry.grid(row=0, column=3, padx=10)

        # Matplotlib Plot
        self.fig = Figure(figsize=(7, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=content_frame)
        self.canvas.get_tk_widget().pack(pady=10)

        # Matplotlib Navigation Toolbar (Zoom/Pan)
        self.toolbar = NavigationToolbar2Tk(self.canvas, content_frame)
        self.toolbar.update()
        self.toolbar.pack(pady=5)

        # Button Frame
        button_frame = tk.Frame(content_frame, bg="white")
        button_frame.pack(pady=20)

        # Start PWM Monitor Button
        self.start_button = tk.Button(
            button_frame,
            text="Start Square Wave",
            command=self.start_pwm_monitoring,
            bg="#4CAF50",
            activebackground="#45A049",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20,
            height=2,
            bd=0,
            relief="ridge",
            cursor="hand2"
        )
        self.start_button.grid(row=0, column=0, padx=10)

        # Start Sinewave Button
        self.sine_button = tk.Button(
            button_frame,
            text="Start Sinewave",
            command=self.start_sinewave,
            bg="#2196F3",
            activebackground="#1976D2",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20,
            height=2,
            bd=0,
            relief="ridge",
            cursor="hand2"
        )
        self.sine_button.grid(row=0, column=1, padx=10)

        # Stop Button
        self.stop_button = tk.Button(
            button_frame,
            text="Stop Plotting",
            command=self.stop_plotting,
            bg="#f44336",
            activebackground="#d32f2f",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20,
            height=2,
            bd=0,
            relief="ridge",
            cursor="hand2"
        )
        self.stop_button.grid(row=0, column=2, padx=10)

        # Data Storage
        self.time_values = []
        self.signal_values = []
        
        # Update scroll region after initial layout
        self.after_idle(self._update_scroll_region)

    def _on_mousewheel(self, event):
        """Handle mousewheel scrolling on Windows and Linux"""
        self.canvas_scroll.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _update_scroll_region(self):
        """Update the scroll region of the canvas"""
        self.canvas_scroll.update_idletasks()
        self.canvas_scroll.configure(scrollregion=self.canvas_scroll.bbox("all"))

    def on_freq_change(self, *args):
        if self.updating_params:
            return
        
        try:
            freq = self.freq_var.get()
            if freq > 0:
                self.updating_params = True
                self.time_ms_var.set(round(1000.0 / freq, 4))
                self.updating_params = False
        except:
            pass

    def on_time_change(self, *args):
        if self.updating_params:
            return
            
        try:
            time_ms = self.time_ms_var.get()
            if time_ms > 0:
                self.updating_params = True
                self.freq_var.set(round(1000.0 / time_ms, 2))
                self.updating_params = False
        except:
            pass

    def send_command(self, command):
        try:
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.reset_input_buffer()
                self.serial_conn.write((command + '\n').encode())
                print(f"Sent: {command}")
        except Exception as e:
            print(f"Error sending command '{command}': {e}")

    def start_pwm_monitoring(self):
        self.curr_wave_type = "square"
        self.sim_index = 0
        self.time_values = []
        self.signal_values = []
        self.send_command("ACH1ON9B")
        self.send_command("APWMON5B")
        if not self.plotting_started:
            self.plotting_started = True
            self.update_pwm_plot()

    def start_sinewave(self):
        self.curr_wave_type = "sine"
        self.sim_index = 0
        self.time_values = []
        self.signal_values = []
        self.send_command("ACH1ON9B")
        self.send_command("APWMON5B")
        self.send_command("ASINEON6B")
        if not self.plotting_started:
            self.plotting_started = True
            self.update_pwm_plot()

    def stop_plotting(self):
        self.plotting_started = False
        print("Plotting stopped.")

    def update_pwm_plot(self):
        if not self.plotting_started:
            return

        try:
            import math
            import time
            
            # Use real physical parameters
            freq = self.freq_var.get()
            amplitude = self.voltage_var.get()
            offset = self.offset_var.get()
            delay_percent = self.delay_var.get()
            
            # Phase shift from delay: 100% = 2 * pi
            phase_shift = (delay_percent / 100.0) * 2.0 * math.pi
            
            # Virtual sampling logic for simulation
            num_points = 5 
            
            for _ in range(num_points):
                # Calculate current time in seconds related to simulation index
                t = self.sim_index * (1.0 / self.sampling_rate)
                angle = 2.0 * math.pi * freq * t + phase_shift
                
                if self.curr_wave_type == "square":
                    # Square wave: Center around Offset, height is Amplitude
                    # Wave goes from Offset - A/2 to Offset + A/2? 
                    # Usually Offset is the baseline for PWM.
                    # User said "related", let's do: base = Offset, peak = Offset + Amplitude
                    val_norm = 1.0 if math.sin(angle) >= 0 else 0.0
                    value = offset + val_norm * amplitude
                else:
                    # Sine wave: v(t) = Offset + (Amplitude/2) * (1 + sin(angle))
                    # This maps 0-Amplitude swing starting from Offset
                    value = offset + (amplitude / 2.0) * (1.0 + math.sin(angle))
                
                # Clip to 0-5V as requested
                value = max(0, min(5.0, value))
                
                self.signal_values.append(value)
                self.time_values.append(t * 1000.0) # Convert to ms for plot
                self.sim_index += 1

        except Exception as e:
            print(f"Error generating simulated PWM data: {e}")

        # Keep last 1000 points to show a few cycles
        self.time_values = self.time_values[-1000:]
        self.signal_values = self.signal_values[-1000:]

        self.redraw_plot()

        # Continue updating
        self.after(50, self.update_pwm_plot)

    def redraw_plot(self):
        self.ax.clear()
        
        if self.curr_wave_type == "square":
            # Use step for digital-looking square wave
            self.ax.step(self.time_values, self.signal_values, color='blue', linewidth=2, where='post')
        else:
            # Use plot for smooth sine wave
            self.ax.plot(self.time_values, self.signal_values, color='blue', linewidth=2)
            
        title_text = "PWM Square Wave" if self.curr_wave_type == "square" else "PWM Sine Wave"
        self.ax.set_title(f"{title_text} - Time vs Voltage")
        self.ax.set_xlabel("Time (ms)")
        self.ax.set_ylabel("Voltage (V)")
        self.ax.set_ylim(-0.5, 6.0) # Show 0-5V clearly
        self.ax.grid(True)
        self.canvas.draw()
        # Update scroll region after plot update
        self._update_scroll_region()
