import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
import json
import csv
import os

class Oscilloscope(tk.Frame):
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent)
        self.master = parent
        self.serial_conn = serial_conn
        self.configure(bg="white")
        self.pack(fill=tk.BOTH, expand=True)

        self.active_channel = -1

        self.channels = [
            {"name": "Channel 1", "color": 'green', "visible": False, "gain": 0.5, "cursor_color": 'green', "file_path": None, "data": None},
            {"name": "Channel 2", "color": '#C71585', "visible": False, "gain": 0.5, "cursor_color": '#C71585', "file_path": None, "data": None},
            {"name": "Channel 3", "color": 'blue', "visible": False, "gain": 0.5, "cursor_color": 'blue', "file_path": None, "data": None}
        ]

        self.fixed_x_range = 100
        self.x_offset = 0

        self.fixed_y_min = 0.0
        self.fixed_y_max = 3.3
        self.y_axis_fixed = True

        self.latest_data = {i: ([], []) for i in range(3)}  # X, Y data for each channel
        self.raw_adc_data = {i: ([], []) for i in range(3)}  # Raw data for hover display

        self.gain_options = [
            {"display": "500 mV/div", "value": 0.5},
            {"display": "250 mV/div", "value": 0.25},
            {"display": "100 mV/div", "value": 0.1},
            {"display": "50 mV/div", "value": 0.05},
            {"display": "20 mV/div", "value": 0.02},
            {"display": "10 mV/div", "value": 0.01},
            {"display": "5 mV/div", "value": 0.005},
            {"display": "2 mV/div", "value": 0.002}
        ]
        self.gain_display_values = [opt["display"] for opt in self.gain_options]

        # Initialize channel cursors
        self.channel_cursors = {
            i: {"clicks": [], "cursor1": None, "cursor2": None, "label1": None, "label2": None,
                "delta_text": None, "delta_label": None, "active": (i == 0)}
            for i in range(3)
        }

        # File loading controls
        file_frame = ttk.LabelFrame(self, text="File Loading")
        file_frame.pack(side=tk.TOP, fill=tk.X, pady=5, padx=10)

        for i, channel in enumerate(self.channels):
            file_channel_frame = ttk.Frame(file_frame)
            file_channel_frame.pack(fill=tk.X, padx=5, pady=3)

            ttk.Label(file_channel_frame, text=f"{channel['name']}:").pack(side=tk.LEFT, padx=5)
            
            channel["file_label"] = ttk.Label(file_channel_frame, text="No file loaded", foreground="gray")
            channel["file_label"].pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
            
            ttk.Button(file_channel_frame, text="Load File", 
                      command=lambda idx=i: self.load_channel_file(idx)).pack(side=tk.LEFT, padx=5)
            
            ttk.Button(file_channel_frame, text="Clear", 
                      command=lambda idx=i: self.clear_channel_data(idx)).pack(side=tk.LEFT, padx=5)

        control_frame = ttk.Frame(self)
        control_frame.pack(side=tk.TOP, fill=tk.X, pady=5, padx=10)

        nav_frame = ttk.Frame(self)
        nav_frame.pack(side=tk.TOP, fill=tk.X, pady=5, padx=10)

        ttk.Label(nav_frame, text="Navigate to X:").pack(side=tk.LEFT, padx=5)
        self.nav_entry = ttk.Entry(nav_frame, width=15)
        self.nav_entry.pack(side=tk.LEFT, padx=5)
        self.nav_entry.bind("<Return>", self.navigate_to_x)
        ttk.Button(nav_frame, text="Go", command=self.navigate_to_x).pack(side=tk.LEFT, padx=5)

        channels_frame = ttk.LabelFrame(self, text="Channel Controls")
        channels_frame.pack(side=tk.TOP, fill=tk.X, pady=5, padx=10)

        for i, channel in enumerate(self.channels):
            channel_frame = ttk.Frame(channels_frame)
            channel_frame.pack(fill=tk.X, padx=5, pady=3)

            channel["var_visible"] = tk.BooleanVar(value=channel["visible"])
            ttk.Checkbutton(
                channel_frame, text=channel["name"],
                variable=channel["var_visible"],
                command=lambda idx=i: self.update_channel_visibility(idx)
            ).pack(side=tk.LEFT, padx=5)

            ttk.Label(channel_frame, text="   ", background=channel["color"]).pack(side=tk.LEFT, padx=5)

            channel["var_gain_display"] = tk.StringVar(value=self.gain_display_values[0])
            ttk.Label(channel_frame, text="Gain:").pack(side=tk.LEFT, padx=5)
            gain_cb = ttk.Combobox(
                channel_frame, textvariable=channel["var_gain_display"],
                values=self.gain_display_values, state="readonly", width=10
            )
            gain_cb.pack(side=tk.LEFT, padx=5)
            gain_cb.bind("<<ComboboxSelected>>", lambda event, idx=i: self.on_gain_change(event, idx))
            channel["gain_cb"] = gain_cb

            channel["var_active"] = tk.BooleanVar(value=(i == 0))
            channel["active_cb"] = ttk.Checkbutton(
                channel_frame, text="Active",
                variable=channel["var_active"],
                command=lambda idx=i: self.toggle_active_channel(idx)
            )
            channel["active_cb"].pack(side=tk.LEFT, padx=5)
            if not channel["visible"]:
                channel["active_cb"].config(state="disabled")

        for i, ch in enumerate(self.channels):
            if ch["var_active"].get():
                self.active_channel = i
                break

        self.pan_mode_var = tk.BooleanVar(value=False)
        self.zoom_mode_var = tk.BooleanVar(value=False)
        self.auto_scale_var = tk.BooleanVar(value=False)  # Default to False for static data
        self.y_axis_fixed_var = tk.BooleanVar(value=True)

        self.pan_checkbutton = ttk.Checkbutton(control_frame, text="Pan Mode", variable=self.pan_mode_var)
        self.pan_checkbutton.pack(side=tk.LEFT, padx=5)
        
        self.zoom_checkbutton = ttk.Checkbutton(control_frame, text="Zoom Mode", variable=self.zoom_mode_var)
        self.zoom_checkbutton.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="Reset View", command=self.reset_view).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(control_frame, text="Auto Scale", variable=self.auto_scale_var, command=self.toggle_auto_scale).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(control_frame, text="Fixed Y-Axis", variable=self.y_axis_fixed_var, command=self.toggle_y_axis_mode).pack(side=tk.LEFT, padx=5)
        
        # Animation controls
        anim_frame = ttk.LabelFrame(control_frame, text="Animation")
        anim_frame.pack(side=tk.LEFT, padx=5)
        self.anim_button = ttk.Button(anim_frame, text="Start Animation", command=self.toggle_animation)
        self.anim_button.pack(side=tk.LEFT, padx=2)
        ttk.Label(anim_frame, text="Speed:").pack(side=tk.LEFT, padx=2)
        self.speed_var = tk.IntVar(value=50)
        self.speed_scale = ttk.Scale(anim_frame, from_=10, to=200, variable=self.speed_var, orient=tk.HORIZONTAL, length=100, command=self.update_animation_speed)
        self.speed_scale.pack(side=tk.LEFT, padx=2)
        self.speed_label = ttk.Label(anim_frame, text="50ms")
        self.speed_label.pack(side=tk.LEFT, padx=2)

        # === Matplotlib Setup ===
        self.fig, self.ax = plt.subplots(figsize=(10, 5))
        self.ax.set_clip_on(False)

        self.fig.subplots_adjust(left=0.15, right=0.8, top=0.8, bottom=0.15)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=5)

        self.info_frame = ttk.Frame(self)
        self.info_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=2)

        self.hover_label = tk.Label(self.info_frame, text="", anchor="w", bg="white")
        self.hover_label.pack(side=tk.TOP, fill=tk.X)

        self.coord_label = ttk.Label(self.info_frame, text="X: ---, Y: ---", anchor='center')
        self.coord_label.pack(side=tk.TOP, fill=tk.X)

        self.popup = tk.Label(self, text="", bg="lightyellow", relief=tk.SOLID, bd=1)
        self.popup.place_forget()

        # Initialize cursor and zoom state
        self.h_cursor1 = self.h_cursor2 = None
        self.h_label1 = self.h_label2 = self.h_delta_label = None
        self.h_cursor_clicks = []
        self.dragging = None
        self.pan_start_x = self.pan_start_y = None
        self.original_xlim = self.original_ylim = None
        self.zoom_start_x = self.zoom_start_y = None
        self.zoom_rect = None

        self.auto_scale = False
        self.user_has_interacted = False

        # Animation state
        self.is_animating = False
        self.animation_index = {i: 0 for i in range(3)}  # Current index for each channel
        self.animation_speed = 50  # milliseconds between updates
        self.animation_job = None
        self.points_per_update = 5  # Number of points to add per animation frame

        # Initialize channel delta text elements
        for i in range(3):
            delta_text = self.ax.text(
                0.7, 0.95 - (i * 0.15), '',
                transform=self.ax.transAxes,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor=self.channels[i]["color"], alpha=0.3),
                visible=False,
                clip_on=False,
                zorder=10
            )
            self.channel_cursors[i]["delta_text"] = delta_text

        self.delta_text = self.ax.text(
            0.7, 0.95, '', 
            transform=self.ax.transAxes,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='gray', alpha=0.3),
            visible=False,
            clip_on=False,
            zorder=10
        )

        self.delta_y_text = self.ax.text(
            0.7, 0.85, '', 
            transform=self.ax.transAxes,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='gray', alpha=0.3),
            visible=False,
            clip_on=False,
            zorder=10
        )

        self.h_label1 = None
        self.h_label2 = None
        self.h_delta_label = None

        for i in range(3):
            self.channel_cursors[i]["label1"] = None
            self.channel_cursors[i]["label2"] = None
            self.channel_cursors[i]["delta_label"] = None

        self.pan_mode_var.trace_add('write', self.update_mode_checkboxes)
        self.zoom_mode_var.trace_add('write', self.update_mode_checkboxes)

        # === Connect Events ===
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)
        self.canvas.mpl_connect("button_press_event", self.on_click)
        self.canvas.mpl_connect("button_release_event", self.on_release)
        
        self.toggle_auto_scale()
        self.toggle_y_axis_mode()

        self.plot()

    def load_channel_file(self, channel_idx):
        """Load data file for a specific channel"""
        file_path = filedialog.askopenfilename(
            title=f"Load Data File for {self.channels[channel_idx]['name']}",
            filetypes=[
                ("CSV files", "*.csv"),
                ("JSON files", "*.json"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # Try to load based on file extension
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext == '.csv':
                # Try to load as CSV
                df = pd.read_csv(file_path)
                # Assume first column is X (index/time), second is Y (value)
                if len(df.columns) >= 2:
                    x_data = df.iloc[:, 0].values.tolist()
                    y_data = df.iloc[:, 1].values.tolist()
                else:
                    # If only one column, use index as X
                    x_data = list(range(len(df)))
                    y_data = df.iloc[:, 0].values.tolist()
                    
            elif ext == '.json':
                # Try to load as JSON
                with open(file_path, 'r') as f:
                    data = json.load(f)
                # Support different JSON formats
                if isinstance(data, dict):
                    if 'x' in data and 'y' in data:
                        x_data = data['x']
                        y_data = data['y']
                    elif 'indices' in data and 'values' in data:
                        x_data = data['indices']
                        y_data = data['values']
                    elif 'time' in data and 'voltage' in data:
                        x_data = data['time']
                        y_data = data['voltage']
                    else:
                        # Try first two keys
                        keys = list(data.keys())
                        if len(keys) >= 2:
                            x_data = data[keys[0]]
                            y_data = data[keys[1]]
                        else:
                            raise ValueError("JSON format not recognized")
                elif isinstance(data, list):
                    # List of [x, y] pairs
                    if len(data) > 0 and isinstance(data[0], list) and len(data[0]) == 2:
                        x_data = [item[0] for item in data]
                        y_data = [item[1] for item in data]
                    else:
                        raise ValueError("JSON list format not recognized")
                else:
                    raise ValueError("JSON format not recognized")
                    
            else:
                # Try to load as text file (space or comma separated)
                x_data = []
                y_data = []
                with open(file_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue
                        parts = line.replace(',', ' ').split()
                        if len(parts) >= 2:
                            try:
                                x_data.append(float(parts[0]))
                                y_data.append(float(parts[1]))
                            except ValueError:
                                continue
                        elif len(parts) == 1:
                            # Single value, use index as X
                            try:
                                y_data.append(float(parts[0]))
                            except ValueError:
                                continue
                
                if not x_data and y_data:
                    # If no X data, use index
                    x_data = list(range(len(y_data)))
            
            if not x_data or not y_data:
                raise ValueError("No valid data found in file")
            
            # Store the data
            self.channels[channel_idx]["data"] = (x_data, y_data)
            self.channels[channel_idx]["file_path"] = file_path
            
            # Update file label
            filename = os.path.basename(file_path)
            self.channels[channel_idx]["file_label"].config(
                text=f"{filename} ({len(x_data)} points)", 
                foreground="green"
            )
            
            # Auto-enable channel visibility if data is loaded
            if not self.channels[channel_idx]["var_visible"].get():
                self.channels[channel_idx]["var_visible"].set(True)
                self.update_channel_visibility(channel_idx)
            
            # Reset animation index for this channel
            self.animation_index[channel_idx] = 0
            
            # Stop animation if running (to reset)
            if self.is_animating:
                self.stop_animation()
            
            self.plot()
            messagebox.showinfo("Success", f"Loaded {len(x_data)} data points from {filename}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file:\n{str(e)}")
            self.channels[channel_idx]["file_label"].config(text="Load failed", foreground="red")

    def clear_channel_data(self, channel_idx):
        """Clear data for a specific channel"""
        self.channels[channel_idx]["data"] = None
        self.channels[channel_idx]["file_path"] = None
        self.channels[channel_idx]["file_label"].config(text="No file loaded", foreground="gray")
        self.channels[channel_idx]["var_visible"].set(False)
        self.animation_index[channel_idx] = 0
        self.update_channel_visibility(channel_idx)
        self.plot()

    def update_channel_visibility(self, channel_idx):
        """Update channel visibility and enable/disable controls"""
        channel = self.channels[channel_idx]
        is_checked = channel["var_visible"].get()
        
        if is_checked and channel["data"] is None:
            messagebox.showwarning("Warning", f"Please load a data file for {channel['name']} first.")
            channel["var_visible"].set(False)
            return
        
        if is_checked:
            if not self.auto_scale:
                channel["active_cb"].config(state="normal")
            else:
                channel["active_cb"].config(state="disabled")
        else:
            channel["active_cb"].config(state="disabled")
            channel["var_active"].set(False)
            self.channel_cursors[channel_idx]["active"] = False
            
            # Clear cursors and labels
            cursor_data = self.channel_cursors[channel_idx]
            cursor_data["clicks"].clear()
            for key in ["cursor1", "cursor2"]:
                if cursor_data[key]:
                    cursor_data[key].set_visible(False)
            for key in ["label1", "label2", "delta_label"]:
                if cursor_data[key]:
                    cursor_data[key].remove()
                    cursor_data[key] = None
            if cursor_data["delta_text"]:
                cursor_data["delta_text"].set_visible(False)
            
            if self.active_channel == channel_idx:
                for attr in ["h_cursor1", "h_cursor2", "h_label1", "h_label2", "h_delta_label"]:
                    obj = getattr(self, attr)
                    if obj:
                        obj.remove() if "label" in attr else obj.set_visible(False)
                        setattr(self, attr, None)
                self.h_cursor_clicks.clear()
        
        self.update_plot()
        self.toggle_y_axis_mode()

    def on_gain_change(self, event, channel_idx):
        """Handle gain combobox selection change"""
        channel = self.channels[channel_idx]
        selected_display = channel["var_gain_display"].get()
        
        for option in self.gain_options:
            if option["display"] == selected_display:
                channel["gain"] = option["value"]
                break
        
        self.update_plot()

    def toggle_active_channel(self, channel_idx):
        """Allow toggling the active channel on/off"""
        channel = self.channels[channel_idx]

        if not channel["var_visible"].get():
            channel["var_active"].set(False)
            self.channel_cursors[channel_idx]["active"] = False
            channel["active_cb"].config(state="disabled")
            return

        is_being_activated = channel["var_active"].get()

        if not is_being_activated:
            self.channel_cursors[channel_idx]["active"] = False
            if self.active_channel == channel_idx:
                self.active_channel = -1

            cursor_data = self.channel_cursors[channel_idx]
            cursor_data["clicks"] = []

            for key in ["cursor1", "cursor2", "label1", "label2", "delta_label"]:
                obj = cursor_data.get(key)
                if obj:
                    if "label" in key:
                        obj.remove()
                    else:
                        obj.set_visible(False)
                    cursor_data[key] = None
            if cursor_data["delta_text"]:
                cursor_data["delta_text"].set_visible(False)

            if self.h_cursor1:
                self.h_cursor1.set_visible(False)
            if self.h_cursor2:
                self.h_cursor2.set_visible(False)
            for label in [self.h_label1, self.h_label2, self.h_delta_label]:
                if label:
                    label.remove()
            self.h_cursor1 = self.h_cursor2 = self.h_label1 = self.h_label2 = self.h_delta_label = None
            self.h_cursor_clicks = []

            self.canvas.draw_idle()
            return

        # Make this the only active channel
        for i, ch in enumerate(self.channels):
            is_current = (i == channel_idx)
            ch["var_active"].set(is_current)
            self.channel_cursors[i]["active"] = is_current
            if is_current:
                self.active_channel = i

    def plot(self):
        """Plot all visible channels"""
        self.ax.clear()
        has_visible_channels = False

        all_indices = []
        all_amplified_voltages = []

        self.latest_data = {}
        self.raw_adc_data = {}

        for i, channel in enumerate(self.channels):
            if not channel["var_visible"].get() or channel["data"] is None:
                continue

            has_visible_channels = True
            x_data, y_data = channel["data"]

            # During animation, only show data up to current index
            if self.is_animating and i in self.animation_index:
                current_idx = self.animation_index[i]
                if current_idx < len(x_data):
                    x_data = x_data[:current_idx]
                    y_data = y_data[:current_idx]
                else:
                    # Animation complete for this channel
                    pass

            # Calculate gain multiplier
            base_gain = 0.5
            user_gain = channel["gain"]
            gain_multiplier = base_gain / user_gain

            # Convert Y data to voltages if needed (assuming ADC values 0-1023)
            # If data is already in volts, skip conversion
            if y_data and max(y_data) > 5.0:  # Likely ADC values (0-1023)
                voltages = [(v / 1023.0) * 3.3 for v in y_data]
            else:  # Already in volts
                voltages = y_data if y_data else []

            # Amplify signal around midpoint (1.65V)
            amplified_voltages = [(v - 1.65) * gain_multiplier + 1.65 for v in voltages]
            
            # Store data
            self.latest_data[i] = (x_data, amplified_voltages)
            self.raw_adc_data[i] = (x_data, y_data)

            all_indices.extend(x_data)
            all_amplified_voltages.extend(amplified_voltages)

            display_value = next(
                (opt["display"] for opt in self.gain_options if opt["value"] == channel["gain"]),
                "500 mV/div"
            )

            self.ax.plot(
                x_data, amplified_voltages,
                label=f"{channel['name']} ({display_value})",
                color=channel["color"]
            )

        if not has_visible_channels:
            self.ax.set_xlim(self.x_offset, self.x_offset + self.fixed_x_range)
            self.ax.set_ylim(self.fixed_y_min, self.fixed_y_max)
            self.ax.set_xlabel("Sample Index / Time")
            self.ax.set_ylabel("Voltage (V)")
            self.ax.set_title("Static Data Viewer - No Active Channels")
            self.ax.grid(True)
            self.canvas.draw_idle()
            return

        # Set X-axis limits
        if all_indices and not self.user_has_interacted:
            max_index = max(all_indices)
            min_index = min(all_indices)
            x_range = max_index - min_index
            
            if x_range > 0:
                self.x_offset = min_index
                self.fixed_x_range = x_range * 1.1  # 10% padding
            else:
                self.x_offset = 0
                self.fixed_x_range = 100

        self.ax.set_xlim(self.x_offset, self.x_offset + self.fixed_x_range)
        
        # Set Y-axis
        if self.y_axis_fixed:
            self.ax.set_ylim(self.fixed_y_min, self.fixed_y_max)
        else:
            if self.auto_scale or not self.user_has_interacted:
                if all_amplified_voltages:
                    y_min, y_max = min(all_amplified_voltages), max(all_amplified_voltages)
                    y_range = y_max - y_min if y_max > y_min else 0.01
                    y_padding = y_range * 0.1
                    self.ax.set_ylim(y_min - y_padding, y_max + y_padding)
                else:
                    self.ax.set_ylim(0, 3.3)

        self.ax.set_xlabel("Sample Index / Time")
        self.ax.set_ylabel("Amplified Voltage (V)")
        title = "Animated Data Viewer" if self.is_animating else "Static Data Viewer"
        self.ax.set_title(title)
        self.ax.grid(True)
        self.ax.legend()
        self.canvas.draw_idle()

    def toggle_y_axis_mode(self):
        """Toggle between fixed and dynamic Y-axis"""
        self.y_axis_fixed = self.y_axis_fixed_var.get()

        for channel in self.channels:
            is_channel_on = channel["var_visible"].get()
            gain_cb = channel.get("gain_cb")

            if gain_cb:
                if self.y_axis_fixed and is_channel_on:
                    gain_cb.config(state="readonly")
                else:
                    gain_cb.config(state="disabled")

    def navigate_to_x(self, event=None):
        """Navigate to a specific X-axis value"""
        try:
            target_x = float(self.nav_entry.get())
            self.x_offset = target_x
            self.user_has_interacted = True
            self.plot()
            self.nav_entry.delete(0, tk.END)
        except ValueError:
            pass

    def update_plot(self, event=None):
        """Update the plot"""
        self.plot()

    def update_mode_checkboxes(self, *args):
        """Ensure only one mode (pan or zoom) is active at a time"""
        if self.pan_mode_var.get() and self.zoom_mode_var.get():
            var_name = str(args[0]) if args else ""
            if 'pan' in var_name.lower():
                self.zoom_mode_var.set(False)
            else:
                self.pan_mode_var.set(False)

    def toggle_auto_scale(self):
        """Toggle auto-scale mode"""
        self.auto_scale = self.auto_scale_var.get()
        
        if self.auto_scale:
            self.pan_checkbutton.config(state="disabled")
            self.zoom_checkbutton.config(state="disabled")
            self.pan_mode_var.set(False)
            self.zoom_mode_var.set(False)
            
            for channel in self.channels:
                channel["var_active"].set(False)
                channel["active_cb"].config(state="disabled")
            
            self.active_channel = -1
        else:
            self.pan_checkbutton.config(state="normal")
            self.zoom_checkbutton.config(state="normal")
            
            for channel in self.channels:
                if channel["var_visible"].get():
                    channel["active_cb"].config(state="normal")
                else:
                    channel["active_cb"].config(state="disabled")

    def reset_view(self):
        """Reset the view to default settings"""
        self.user_has_interacted = False
        self.auto_scale = False
        # Don't automatically set auto_scale_var to True for static data
        self.auto_scale_var.set(False)
        self.x_offset = 0
        
        # Reset X range based on loaded data
        all_indices = []
        for i, channel in enumerate(self.channels):
            if channel["var_visible"].get() and channel["data"] is not None:
                x_data, _ = channel["data"]
                all_indices.extend(x_data)
        
        if all_indices:
            min_index = min(all_indices)
            max_index = max(all_indices)
            x_range = max_index - min_index
            if x_range > 0:
                self.x_offset = min_index
                self.fixed_x_range = x_range * 1.1
            else:
                self.x_offset = 0
                self.fixed_x_range = 100
        else:
            self.x_offset = 0
            self.fixed_x_range = 100
        
        self.y_axis_fixed = True
        self.y_axis_fixed_var.set(True)
        
        if hasattr(self, 'zoom_rect') and self.zoom_rect:
            try:
                self.zoom_rect.set_visible(False)
            except:
                pass
        
        self.pan_mode_var.set(False)
        self.zoom_mode_var.set(False)
        
        # Reset animation indices if not animating
        if not self.is_animating:
            for i in range(3):
                self.animation_index[i] = 0
        
        self.update_plot()

    # Include all the mouse interaction methods from oscilloscope.py
    # (on_mouse_move, on_click, on_release, on_drag, etc.)
    # These are identical to the oscilloscope version
    
    def on_mouse_move(self, event):
        """Handle mouse movement for hover display"""
        if self.dragging is not None:
            self.on_drag(event)
            return
        
        if event.inaxes == self.ax and event.xdata is not None and event.ydata is not None:
            x_val = event.xdata
            y_val = event.ydata

            if self.active_channel == -1 or self.active_channel not in self.raw_adc_data:
                self.coord_label.config(text="Index: ---, Value: ---")
                self.popup.place_forget()
                return

            indices, raw_values = self.raw_adc_data[self.active_channel]
            
            if self.active_channel in self.latest_data:
                _, amplified_values = self.latest_data[self.active_channel]
            else:
                self.coord_label.config(text="Index: ---, Value: ---")
                self.popup.place_forget()
                return

            if not indices or not raw_values or not amplified_values:
                self.coord_label.config(text="Index: ---, Value: ---")
                self.popup.place_forget()
                return

            idx = min(range(len(indices)), key=lambda i: abs(indices[i] - x_val))
            nearest_index = indices[idx]
            nearest_raw = raw_values[idx]
            nearest_amplified = amplified_values[idx]

            y_threshold = 0.02 * (self.ax.get_ylim()[1] - self.ax.get_ylim()[0])

            if abs(y_val - nearest_amplified) < y_threshold:
                self.coord_label.config(
                    text=f"Index: {nearest_index:.3f}, Value: {nearest_raw:.3f} ({self.channels[self.active_channel]['name']})"
                )

                mouse_x = self.master.winfo_pointerx() - self.master.winfo_rootx()
                mouse_y = self.master.winfo_pointery() - self.master.winfo_rooty()

                max_x = self.winfo_width() - 100
                max_y = self.winfo_height() - 40
                popup_x = min(mouse_x + 10, max_x)
                popup_y = min(mouse_y + 10, max_y)

                self.popup.config(text=f"X: {nearest_index:.3f}, Y: {nearest_raw:.3f}")
                self.popup.place(x=popup_x, y=popup_y)
            else:
                self.coord_label.config(text="Index: ---, Value: ---")
                self.popup.place_forget()
        else:
            self.coord_label.config(text="Index: ---, Value: ---")
            self.popup.place_forget()

    def on_click(self, event):
        """Handle mouse click events"""
        if event.inaxes != self.ax:
            return
        
        if event.button in [1, 2, 3] and (self.pan_mode_var.get() or self.zoom_mode_var.get()):
            self.user_has_interacted = True
            self.auto_scale_var.set(False)
            self.auto_scale = False

        x = event.xdata
        y = event.ydata
        
        if x is None or y is None:
            return
            
        current_channel = self.active_channel
        cursor_color = self.channels[current_channel]["cursor_color"] if current_channel >= 0 else 'black'

        # Pan mode
        if (event.button == 2) or (event.button == 1 and self.pan_mode_var.get() and not self.zoom_mode_var.get()):
            self.dragging = 'pan'
            self.pan_start_x = x
            self.pan_start_y = y
            self.original_xlim = self.ax.get_xlim()
            self.original_ylim = self.ax.get_ylim()
            self.canvas.get_tk_widget().config(cursor="fleur")
            return

        # Zoom mode
        if event.button == 1 and self.zoom_mode_var.get():
            self.dragging = 'zoom'
            self.zoom_start_x = x
            self.zoom_start_y = y
            
            if hasattr(self, 'zoom_rect') and self.zoom_rect is not None:
                try:
                    self.zoom_rect.remove()
                except:
                    pass
                self.zoom_rect = None
            
            from matplotlib.patches import Rectangle
            self.zoom_rect = Rectangle(
                (x, y), 0, 0, 
                edgecolor='red', 
                facecolor='red', 
                alpha=0.2, 
                linewidth=2,
                linestyle='--'
            )
            self.ax.add_patch(self.zoom_rect)
            self.canvas.draw_idle()
            return

        # Cursor placement (same as oscilloscope.py)
        if not self.pan_mode_var.get() and not self.zoom_mode_var.get():
            if event.button == 1:
                if current_channel < 0 or not self.channel_cursors[current_channel]["active"]:
                    return

                if current_channel not in self.latest_data:
                    return

                time_data, _ = self.latest_data[current_channel]
                if len(time_data) == 0 or x < time_data[0] or x > time_data[-1]:
                    return

                cursor_data = self.channel_cursors[current_channel]
                threshold = (self.ax.get_xlim()[1] - self.ax.get_xlim()[0]) * 0.02

                if cursor_data["cursor1"] and cursor_data["cursor1"].get_visible():
                    cursor1_x = cursor_data["cursor1"].get_xdata()[0]
                    if abs(x - cursor1_x) < threshold:
                        self.dragging = ('v1', current_channel)
                        return

                if cursor_data["cursor2"] and cursor_data["cursor2"].get_visible():
                    cursor2_x = cursor_data["cursor2"].get_xdata()[0]
                    if abs(x - cursor2_x) < threshold:
                        self.dragging = ('v2', current_channel)
                        return

                threshold_y = (self.ax.get_ylim()[1] - self.ax.get_ylim()[0]) * 0.02

                if self.h_cursor1 and self.h_cursor1.get_visible():
                    cursor1_y = self.h_cursor1.get_ydata()[0]
                    if abs(y - cursor1_y) < threshold_y:
                        self.dragging = ('h1',)
                        return

                if self.h_cursor2 and self.h_cursor2.get_visible():
                    cursor2_y = self.h_cursor2.get_ydata()[0]
                    if abs(y - cursor2_y) < threshold_y:
                        self.dragging = ('h2',)
                        return

                # Place cursors
                if len(cursor_data["clicks"]) >= 2:
                    cursor_data["clicks"] = []
                    for key in ["cursor1", "cursor2", "label1", "label2", "delta_label"]:
                        obj = cursor_data.get(key)
                        if obj:
                            if "label" in key:
                                obj.remove()
                            else:
                                obj.set_visible(False)
                            cursor_data[key] = None
                    if cursor_data["delta_text"]:
                        cursor_data["delta_text"].set_visible(False)

                cursor_data["clicks"].append(x)

                if len(cursor_data["clicks"]) == 1:
                    cursor_data["cursor1"] = self.ax.axvline(x, color=cursor_color, linestyle='--', linewidth=1, visible=True)
                    cursor_data["label1"] = self.ax.text(
                        x, 1.02, f'x1={x:.3f}',
                        transform=self.ax.get_xaxis_transform(),
                        color=cursor_color, backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round'),
                        horizontalalignment='center', verticalalignment='bottom'
                    )
                elif len(cursor_data["clicks"]) == 2:
                    cursor_data["cursor2"] = self.ax.axvline(x, color=cursor_color, linestyle='--', linewidth=1, visible=True)
                    cursor_data["label2"] = self.ax.text(
                        x, 1.04, f'x2={x:.3f}',
                        transform=self.ax.get_xaxis_transform(),
                        color=cursor_color, backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round'),
                        horizontalalignment='center'
                    )
                    x1, x2 = cursor_data["clicks"]
                    delta_t = x2 - x1
                    abs_delta_t = abs(delta_t)
                    freq = 1 / abs_delta_t if abs_delta_t != 0 else float('inf')
                    label_text = f'Δt={delta_t:+.4f}\nf={freq:.2f} Hz' if abs_delta_t != 0 else 'Δt=+0.0000\nf=∞ Hz'

                    cursor_data["delta_label"] = self.ax.text(
                        (x1 + x2)/2, 1.06,
                        label_text,
                        transform=self.ax.get_xaxis_transform(),
                        backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round'),
                        horizontalalignment='center'
                    )
                    self.update_vertical_delta(current_channel)

                self.canvas.draw_idle()

            elif event.button == 3:
                if len(self.h_cursor_clicks) >= 2:
                    self.h_cursor_clicks = []
                    for cursor in [self.h_cursor1, self.h_cursor2]:
                        if cursor:
                            cursor.set_visible(False)
                    for label in [self.h_label1, self.h_label2, self.h_delta_label]:
                        if label:
                            label.remove()
                    self.h_cursor1 = self.h_cursor2 = self.h_label1 = self.h_label2 = self.h_delta_label = None

                self.h_cursor_clicks.append(y)

                if len(self.h_cursor_clicks) == 1:
                    self.h_cursor1 = self.ax.axhline(y, color=cursor_color, linestyle='--', linewidth=1, visible=True)
                    self.h_label1 = self.ax.text(
                        1.01, y, f'y1={y:.3f} V',
                        transform=self.ax.get_yaxis_transform(),
                        color=cursor_color, backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round'),
                        horizontalalignment='right', verticalalignment='bottom'
                    )
                elif len(self.h_cursor_clicks) == 2:
                    self.h_cursor2 = self.ax.axhline(y, color=cursor_color, linestyle='--', linewidth=1, visible=True)
                    self.h_label2 = self.ax.text(
                        1.01, y, f'y2={y:.3f} V',
                        transform=self.ax.get_yaxis_transform(),
                        color=cursor_color, backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round'),
                        horizontalalignment='right', verticalalignment='bottom'
                    )
                    y1, y2 = self.h_cursor_clicks
                    delta_v = y2 - y1
                    self.h_delta_label = self.ax.text(
                        1.01, (y1 + y2) / 2,
                        f"y1={y1:.3f} V\ny2={y2:.3f} V\nΔV={delta_v:.4f} V",
                        transform=self.ax.get_yaxis_transform(),
                        color=cursor_color,
                        backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.7, boxstyle='round'),
                        horizontalalignment='left',
                        verticalalignment='center'
                    )

                self.canvas.draw_idle()

    def on_release(self, event):
        """Handle mouse release events"""
        if self.dragging == 'zoom' and hasattr(self, 'zoom_start_x') and self.zoom_start_x is not None:
            if event.inaxes == self.ax and event.xdata is not None and event.ydata is not None:
                x_min = min(self.zoom_start_x, event.xdata)
                x_max = max(self.zoom_start_x, event.xdata)
                y_min = min(self.zoom_start_y, event.ydata)
                y_max = max(self.zoom_start_y, event.ydata)
                
                current_x_range = self.ax.get_xlim()[1] - self.ax.get_xlim()[0]
                current_y_range = self.ax.get_ylim()[1] - self.ax.get_ylim()[0]
                
                min_x_size = current_x_range * 0.01
                min_y_size = current_y_range * 0.01
                
                if (x_max - x_min) > min_x_size and (y_max - y_min) > min_y_size:
                    self.ax.set_xlim(x_min, x_max)
                    self.ax.set_ylim(y_min, y_max)
                    self.x_offset = x_min
                    self.canvas.draw()
            
            if hasattr(self, 'zoom_rect') and self.zoom_rect is not None:
                try:
                    self.zoom_rect.remove()
                except:
                    pass
                self.zoom_rect = None
            
            self.zoom_start_x = None
            self.zoom_start_y = None
            self.canvas.draw_idle()

        if self.dragging == 'pan':
            self.canvas.get_tk_widget().config(cursor="")

        self.dragging = None

    def on_drag(self, event):
        """Handle mouse drag events"""
        if self.dragging is None or event.inaxes != self.ax:
            return

        if self.dragging == 'pan':
            if event.xdata is None or event.ydata is None:
                return
            dx = event.xdata - self.pan_start_x
            dy = event.ydata - self.pan_start_y
            self.ax.set_xlim(self.original_xlim[0] - dx, self.original_xlim[1] - dx)
            self.ax.set_ylim(self.original_ylim[0] - dy, self.original_ylim[1] - dy)
            self.x_offset = self.ax.get_xlim()[0]
            self.canvas.draw_idle()
            return

        if self.dragging == 'zoom' and hasattr(self, 'zoom_start_x') and self.zoom_start_x is not None:
            if event.xdata is None or event.ydata is None:
                return
                
            if hasattr(self, 'zoom_rect') and self.zoom_rect is not None:
                width = event.xdata - self.zoom_start_x
                height = event.ydata - self.zoom_start_y
                
                x_rect = min(self.zoom_start_x, event.xdata)
                y_rect = min(self.zoom_start_y, event.ydata)
                
                self.zoom_rect.set_xy((x_rect, y_rect))
                self.zoom_rect.set_width(abs(width))
                self.zoom_rect.set_height(abs(height))
                self.canvas.draw_idle()
            return

        # Handle cursor dragging (same as oscilloscope.py)
        if isinstance(self.dragging, tuple) and len(self.dragging) == 2:
            cursor_type, channel_idx = self.dragging
            x = event.xdata
            if x is None:
                return

            xmin, xmax = self.ax.get_xlim()
            ymin, ymax = self.ax.get_ylim()
            x = max(min(x, xmax), xmin)
            cursor_data = self.channel_cursors[channel_idx]

            if cursor_type == 'v1' and len(cursor_data["clicks"]) > 0:
                cursor_data["cursor1"].set_xdata([x, x])
                cursor_data["clicks"][0] = x
                if cursor_data["label1"]:
                    cursor_data["label1"].set_transform(self.ax.transData)
                    y_pos = ymax + 0.05 * (ymax - ymin)
                    cursor_data["label1"].set_position((x, y_pos))
                    cursor_data["label1"].set_text(f"x1={x:.3f}")
                    cursor_data["label1"].set_clip_on(False)
                    cursor_data["label1"].set_visible(True)
                    cursor_data["label1"].set_zorder(10)

            elif cursor_type == 'v2' and len(cursor_data["clicks"]) > 1:
                cursor_data["cursor2"].set_xdata([x, x])
                cursor_data["clicks"][1] = x
                if cursor_data["label2"]:
                    cursor_data["label2"].set_transform(self.ax.transData)
                    y_pos = ymax + 0.10 * (ymax - ymin)
                    cursor_data["label2"].set_position((x, y_pos))
                    cursor_data["label2"].set_text(f"x2={x:.3f}")
                    cursor_data["label2"].set_clip_on(False)
                    cursor_data["label2"].set_visible(True)
                    cursor_data["label2"].set_zorder(10)

            if len(cursor_data["clicks"]) == 2:
                x1, x2 = cursor_data["clicks"]
                delta_t = x2 - x1
                freq = 1 / abs(delta_t) if delta_t != 0 else 0
                if cursor_data["delta_label"]:
                    cursor_data["delta_label"].set_transform(self.ax.transData)
                    y_pos = ymax + 0.15 * (ymax - ymin)
                    cursor_data["delta_label"].set_position(((x1 + x2) / 2, y_pos))
                    cursor_data["delta_label"].set_text(f'Δt={abs(delta_t):.4f}\nf={freq:.2f} Hz')
                    cursor_data["delta_label"].set_clip_on(False)
                    cursor_data["delta_label"].set_visible(True)
                    cursor_data["delta_label"].set_zorder(10)

            self.update_vertical_delta(channel_idx)
            self.canvas.draw_idle()
            return

        if isinstance(self.dragging, tuple) and len(self.dragging) == 1:
            cursor_type = self.dragging[0]
            y = event.ydata
            if y is None:
                return

            xmin, xmax = self.ax.get_xlim()
            ymin, ymax = self.ax.get_ylim()
            y = max(min(y, ymax), ymin)
            current_channel = self.active_channel
            cursor_color = self.channels[current_channel]["cursor_color"] if current_channel >= 0 else 'black'

            if cursor_type == 'h1' and len(self.h_cursor_clicks) > 0:
                self.h_cursor1.set_ydata([y, y])
                self.h_cursor_clicks[0] = y
                if self.h_label1:
                    self.h_label1.set_transform(self.ax.transData)
                    x_pos = xmax + 0.02 * (xmax - xmin)
                    self.h_label1.set_position((x_pos, y))
                    self.h_label1.set_text(f"y1={y:.3f} V")
                    self.h_label1.set_clip_on(False)
                    self.h_label1.set_visible(True)
                    self.h_label1.set_zorder(10)

            elif cursor_type == 'h2' and len(self.h_cursor_clicks) > 1:
                self.h_cursor2.set_ydata([y, y])
                self.h_cursor_clicks[1] = y
                if self.h_label2:
                    self.h_label2.set_transform(self.ax.transData)
                    x_pos = xmax + 0.02 * (xmax - xmin)
                    self.h_label2.set_position((x_pos, y))
                    self.h_label2.set_text(f"y2={y:.3f} V")
                    self.h_label2.set_clip_on(False)
                    self.h_label2.set_visible(True)
                    self.h_label2.set_zorder(10)

            if len(self.h_cursor_clicks) == 2:
                y1, y2 = self.h_cursor_clicks
                delta_v = y2 - y1
                if self.h_delta_label:
                    self.h_delta_label.set_transform(self.ax.transData)
                    x_pos = xmin - 0.05 * (xmax - xmin)
                    self.h_delta_label.set_position((x_pos, (y1 + y2) / 2))
                    self.h_delta_label.set_text(f"y1={y1:.3f} V\ny2={y2:.3f} V\nΔV={delta_v:.4f} V")
                    self.h_delta_label.set_clip_on(False)
                    self.h_delta_label.set_visible(True)
                    self.h_delta_label.set_zorder(10)

            self.update_horizontal_delta()
            self.canvas.draw_idle()
            return

    def update_vertical_delta(self, channel_idx):
        """Update delta measurements for a specific channel"""
        if len(self.channel_cursors[channel_idx]["clicks"]) == 2:
            x1, x2 = self.channel_cursors[channel_idx]["clicks"]
            delta_x = x2 - x1
            channel = self.channels[channel_idx]
            
            if delta_x != 0:
                freq = 1 / abs(delta_x)
                freq_text = f"Freq = {freq:.2f} Hz"
            else:
                freq_text = "Freq = ∞ Hz"
                
            self.channel_cursors[channel_idx]["delta_text"].set_text(
                f"Channel {channel_idx+1}\n"
                f"x1 = {x1:.4f}\n"
                f"x2 = {x2:.4f}\n"
                f"ΔTime = {delta_x:.4f}\n"
                f"{freq_text}"
            )
                    
            self.channel_cursors[channel_idx]["delta_text"].set_visible(True)
            self.canvas.draw_idle()

    def update_horizontal_delta(self):
        """Update horizontal delta measurements"""
        if len(self.h_cursor_clicks) == 2:
            delta_y = (self.h_cursor_clicks[1] - self.h_cursor_clicks[0])
            active_channel = self.channels[self.active_channel]
            
            self.delta_y_text.set_text(f"ΔV = {delta_y:.4f} V\n({active_channel['name']})")
            self.delta_y_text.set_bbox(dict(boxstyle='round', facecolor=active_channel['color'], alpha=0.3))
            self.delta_y_text.set_visible(True)

    def toggle_animation(self):
        """Start or stop animation"""
        if self.is_animating:
            self.stop_animation()
        else:
            self.start_animation()

    def start_animation(self):
        """Start animating the data"""
        # Check if any channels have data
        has_data = any(channel["data"] is not None and channel["var_visible"].get() 
                      for channel in self.channels)
        
        if not has_data:
            messagebox.showwarning("Warning", "Please load data files for at least one visible channel first.")
            return
        
        self.is_animating = True
        self.anim_button.config(text="Stop Animation")
        
        # Reset animation indices
        for i in range(3):
            if self.channels[i]["data"] is not None:
                self.animation_index[i] = 0
        
        # Disable some controls during animation
        self.pan_checkbutton.config(state="disabled")
        self.zoom_checkbutton.config(state="disabled")
        self.auto_scale_var.set(False)
        self.auto_scale = False
        
        # Start animation loop
        self.animate()

    def stop_animation(self):
        """Stop animating the data"""
        self.is_animating = False
        self.anim_button.config(text="Start Animation")
        
        # Re-enable controls
        self.pan_checkbutton.config(state="normal")
        self.zoom_checkbutton.config(state="normal")
        
        # Cancel any pending animation
        if self.animation_job:
            self.master.after_cancel(self.animation_job)
            self.animation_job = None
        
        # Show full data
        self.plot()

    def update_animation_speed(self, value=None):
        """Update animation speed from slider"""
        # Get the value - Scale widget passes it as a string
        if value is not None:
            try:
                new_speed = int(float(value))
            except (ValueError, TypeError):
                new_speed = int(self.speed_var.get())
        else:
            new_speed = int(self.speed_var.get())
        
        # Ensure speed is within valid bounds
        new_speed = max(10, min(200, new_speed))
        self.animation_speed = new_speed
        
        # Update the IntVar to match (in case it was set from value parameter)
        self.speed_var.set(new_speed)
        
        self.speed_label.config(text=f"{self.animation_speed}ms")
        
        # If animation is running, reschedule with new speed
        if self.is_animating and self.animation_job:
            self.master.after_cancel(self.animation_job)
            self.animation_job = None
            # Reschedule with new speed
            self.animation_job = self.master.after(self.animation_speed, self.animate)

    def animate(self):
        """Animation loop - called periodically to update the plot"""
        if not self.is_animating:
            return
        
        # Update indices for each visible channel
        all_complete = True
        for i, channel in enumerate(self.channels):
            if channel["var_visible"].get() and channel["data"] is not None:
                x_data, y_data = channel["data"]
                current_idx = self.animation_index[i]
                
                if current_idx < len(x_data):
                    # Increment index
                    new_idx = min(current_idx + self.points_per_update, len(x_data))
                    self.animation_index[i] = new_idx
                    all_complete = False
        
        # Update the plot
        self.plot()
        
        # Continue animation if not all channels are complete
        if not all_complete:
            self.animation_job = self.master.after(self.animation_speed, self.animate)
        else:
            # Animation complete
            self.stop_animation()
            messagebox.showinfo("Animation Complete", "All channels have been fully displayed.")

    def destroy(self):
        """Clean up resources"""
        try:
            if hasattr(self, 'fig'):
                plt.close(self.fig)
            super().destroy()
        except Exception as e:
            print(f"Error during cleanup: {e}")
            super().destroy()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Oscilloscope - Static Data Viewer")
    root.geometry("1200x800")
    app = Oscilloscope(root)
    root.mainloop()


