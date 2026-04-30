import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
import threading
import queue
import re
import csv
import os
import pandas as pd
from threading import Thread
from datetime import datetime

class ChannelThreadManager:
    def __init__(self):
        self.thread = None
        self.stop_event = None
        self.active_channels = set()

    def start_thread(self, channel_idx, target_func, args):
        self.active_channels.add(channel_idx)
        
        # If thread is already running, just add the channel
        if self.thread and self.thread.is_alive():
            print(f"[Thread Manager] Added Channel {channel_idx + 1} to existing thread")
            return
            
        # Start new thread with all active channels
        self.stop_event = threading.Event()
        self.thread = threading.Thread(
            target=target_func, 
            args=(list(self.active_channels), *args, self.stop_event), 
            daemon=True
        )
        self.thread.start()
        print(f"[Thread Manager] Started single thread for channels: {[ch+1 for ch in self.active_channels]}")

    def stop_thread(self, channel_idx):
        self.active_channels.discard(channel_idx)
        
        # If no more active channels, stop the thread
        if not self.active_channels and self.stop_event:
            self.stop_event.set()
            print(f"[Thread Manager] Stopped thread - no active channels")
        else:
            print(f"[Thread Manager] Removed Channel {channel_idx + 1}, remaining: {[ch+1 for ch in self.active_channels]}")
    
    def stop_all_threads(self):
        """Stop all threads and clear active channels"""
        self.active_channels.clear()
        if self.stop_event:
            self.stop_event.set()
        print(f"[Thread Manager] Stopped all threads")


class LogicAnalyzer(tk.Frame):
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent)
        self.master = parent
        self.serial_conn = serial_conn
        self.configure(bg="white")
        self.pack(fill=tk.BOTH, expand=True)

        self.channel_thread_manager = ChannelThreadManager()

        # Logic Analyzer channel commands
        self.channel_commands = {
            0: {"on": b"AIC1ON8B", "off": b"AIC1OFF6B"},
            1: {"on": b"AIC2ON7B", "off": b"AIC2OFF9B"},
            2: {"on": b"AIC3ON6B", "off": b"AIC3OFF8B"},
            3: {"on": b"AIC4ON3B", "off": b"AIC4OFF3B"}
        }

        # PWM command
        self.pwm_command = {"on": b"APWMON5B", "off": b"APWMOFF"}  # Assuming OFF command exists

        self.active_channel = -1

        # Channel configuration
        self.channels = [
            {"name": "Channel 1", "color": 'green', "visible": False, "file_path": None, "file_data": None},
            {"name": "Channel 2", "color": '#C71585', "visible": False, "file_path": None, "file_data": None},
            {"name": "Channel 3", "color": 'blue', "visible": False, "file_path": None, "file_data": None},
            {"name": "Channel 4", "color": 'orange', "visible": False, "file_path": None, "file_data": None}
        ]

        self.live_data = {i: {"indices": [], "digital_values": []} for i in range(4)}
        self.last_index = {i: -1 for i in range(4)}
        
        # Sampled data storage (snapshot of data at capture time)
        self.sampled_data = {i: {"indices": [], "digital_values": [], "timestamp": None} for i in range(4)}
        
        self.max_data_points = None
        self.fixed_x_range = 100
        self.x_offset = 0

        self.continuous_plotting_enabled = True
        self.latest_data = {i: ([], []) for i in range(4)}

        self.channel_queues = [queue.Queue() for _ in range(4)]
        self.pwm_enabled = False

        # Setup UI
        self.setup_ui()

        # Start plotting after GUI loads
        self.after(500, self.start_continuous_plotting)

    def setup_ui(self):
        # Channel controls frame - Combined checkbox and file loading (compact)
        channels_frame = ttk.LabelFrame(self, text="Channel Controls")
        channels_frame.pack(side=tk.TOP, fill=tk.X, pady=2, padx=10)

        for i, channel in enumerate(self.channels):
            channel_frame = ttk.Frame(channels_frame)
            channel_frame.pack(fill=tk.X, padx=3, pady=1)

            # Checkbox for channel visibility (smaller)
            channel["var_visible"] = tk.BooleanVar(value=channel["visible"])
            ttk.Checkbutton(
                channel_frame, text=channel["name"],
                variable=channel["var_visible"],
                command=lambda idx=i: self.update_channel_visibility(idx)
            ).pack(side=tk.LEFT, padx=2)

            # Color indicator (smaller)
            ttk.Label(channel_frame, text="  ", background=channel["color"], width=2).pack(side=tk.LEFT, padx=2)
            
            # Load File button on same row (smaller)
            ttk.Button(channel_frame, text="Load", 
                      command=lambda idx=i: self.load_channel_file(idx)).pack(side=tk.LEFT, padx=2)
            
            # File status label (smaller font)
            channel["file_label"] = ttk.Label(channel_frame, text="No file", foreground="gray", font=('Arial', 8))
            channel["file_label"].pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
            
            # Clear button (smaller)
            ttk.Button(channel_frame, text="Clear", 
                      command=lambda idx=i: self.clear_channel_data(idx)).pack(side=tk.LEFT, padx=2)
            
            # Cursor enable checkbox for this channel (disabled by default)
            channel["var_cursor_enabled"] = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                channel_frame, text="Cursor",
                variable=channel["var_cursor_enabled"],
                command=lambda idx=i: self.toggle_channel_cursor(idx)
            ).pack(side=tk.LEFT, padx=2)

        # PWM control (compact)
        pwm_frame = ttk.Frame(channels_frame)
        pwm_frame.pack(fill=tk.X, padx=3, pady=1)
        
        # self.pwm_var = tk.BooleanVar(value=False)
        # ttk.Checkbutton(
        #     pwm_frame, text="PWM Signal Generation",
        #     variable=self.pwm_var,
        #     command=self.toggle_pwm
        # ).pack(side=tk.LEFT, padx=2)

        # Matplotlib setup - Larger figure size for better visibility
        self.fig, self.ax = plt.subplots(figsize=(14, 8))
        self.fig.subplots_adjust(left=0.12, right=0.95, top=0.95, bottom=0.12)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=5)

        # Info frame
        self.info_frame = ttk.Frame(self)
        self.info_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=2)

        self.hover_label = tk.Label(self.info_frame, text="", anchor="w", bg="white")
        self.hover_label.pack(side=tk.TOP, fill=tk.X)

        self.coord_label = ttk.Label(self.info_frame, text="X: ---, State: ---", anchor='center')
        self.coord_label.pack(side=tk.TOP, fill=tk.X)
        
        # Frequency measurement labels - one per channel
        self.freq_labels = {}
        for i, channel in enumerate(self.channels):
            freq_label = ttk.Label(self.info_frame, text=f"{channel['name']}: Frequency: --- Hz, Period: --- s", 
                                  anchor='center', foreground=channel["color"], font=('Arial', 9, 'bold'))
            freq_label.pack(side=tk.TOP, fill=tk.X)
            self.freq_labels[i] = freq_label

        # Initialize per-channel cursors for frequency measurement
        self.channel_cursors = {
            i: {
                "clicks": [],
                "cursor1": None,
                "cursor2": None,
                "cursor1_x": None,
                "cursor2_x": None,
                "label1": None,
                "label2": None,
                "freq_text": None,
                "enabled": False  # Enable/disable cursor for this channel (disabled by default)
            }
            for i in range(4)
        }

        # Connect events
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)
        self.canvas.mpl_connect("button_press_event", self.on_click)
        
        # Initialize frequency measurement text on plot
        self.freq_text = self.ax.text(
            0.02, 0.98, '',
            transform=self.ax.transAxes,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7),
            visible=False,
            clip_on=False,
            zorder=10,
            fontsize=10
        )

        # Initial plot
        self.plot()

    def load_channel_file(self, channel_idx):
        """Load CSV file for a specific channel"""
        file_path = filedialog.askopenfilename(
            title=f"Load Data File for {self.channels[channel_idx]['name']}",
            filetypes=[
                ("CSV files", "*.csv"),
                ("All files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # Load CSV file
            df = pd.read_csv(file_path)
            
            # Find time and channel columns
            time_col = None
            value_col = None
            
            # Look for time column (time_sec, time, Time, etc.)
            for col in df.columns:
                if 'time' in col.lower():
                    time_col = col
                    break
            
            # Look for channel column (channel_X, channel_X, etc.)
            for col in df.columns:
                if f'channel_{channel_idx+1}' in col.lower() or f'channel{channel_idx+1}' in col.lower():
                    value_col = col
                    break
            
            # If not found, try to use first two columns
            if not time_col or not value_col:
                if len(df.columns) >= 2:
                    time_col = df.columns[0]
                    value_col = df.columns[1]
                else:
                    raise ValueError("Could not identify time and value columns")
            
            # Extract data
            time_data = df[time_col].values.tolist()
            analog_values = df[value_col].values.tolist()
            
            # Normalize values to 0-3.3V range if needed
            # If values are already in 0-3.3V range, use as is
            # If values are in -1 to 1 range (like sine waves), scale to 0-3.3V
            min_val = min(analog_values) if analog_values else 0
            max_val = max(analog_values) if analog_values else 1
            
            if min_val < 0 or max_val > 3.5:
                # Scale from -1 to 1 range to 0 to 3.3V
                # Formula: (val - min) / (max - min) * 3.3
                if max_val - min_val > 0:
                    voltage_values = [(val - min_val) / (max_val - min_val) * 3.3 for val in analog_values]
                else:
                    voltage_values = [val * 1.65 + 1.65 for val in analog_values]  # Scale -1 to 1 -> 0 to 3.3
            else:
                # Values are already in voltage range, use as is
                voltage_values = analog_values
            
            # Store the data with voltage values
            self.channels[channel_idx]["file_data"] = {
                "indices": time_data,
                "voltage_values": voltage_values,
                "analog_values": analog_values  # Keep original for reference
            }
            self.channels[channel_idx]["file_path"] = file_path
            
            # Update file label
            filename = os.path.basename(file_path)
            self.channels[channel_idx]["file_label"].config(
                text=f"{filename} ({len(time_data)} points)", 
                foreground="green"
            )
            
            # Auto-enable channel visibility if data is loaded
            if not self.channels[channel_idx]["var_visible"].get():
                self.channels[channel_idx]["var_visible"].set(True)
                self.update_channel_visibility(channel_idx)
            
            self.plot()
            messagebox.showinfo("Success", f"Loaded {len(time_data)} data points from {filename}")
            print(f"[File Load] Channel {channel_idx+1}: Loaded {len(time_data)} points from {filename}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file:\n{str(e)}")
            self.channels[channel_idx]["file_label"].config(text="Load failed", foreground="red")
            print(f"[File Load] Error loading file for Channel {channel_idx+1}: {e}")

    def clear_channel_data(self, channel_idx):
        """Clear file data for a specific channel"""
        self.channels[channel_idx]["file_data"] = None
        self.channels[channel_idx]["file_path"] = None
        self.channels[channel_idx]["file_label"].config(text="No file", foreground="gray")
        self.channels[channel_idx]["var_visible"].set(False)
        self.update_channel_visibility(channel_idx)
        # Clear cursors for this channel when data is cleared
        self.clear_channel_cursors(channel_idx)
        self.plot()

    def toggle_pwm(self):
        """Toggle PWM signal generation"""
        self.pwm_enabled = self.pwm_var.get()
        if self.serial_conn and self.serial_conn.is_open:
            try:
                command = self.pwm_command["on" if self.pwm_enabled else "off"]
                self.serial_conn.write(command)
                self.serial_conn.flush()  # Ensure command is sent immediately
                print(f"[PWM] Sent: {command.decode()}")
            except Exception as e:
                print(f"[PWM] Error sending command: {e}")
        else:
            print(f"[PWM] Serial connection is not open.")

    def update_channel_visibility(self, channel_idx):
        channel = self.channels[channel_idx]
        is_checked = channel["var_visible"].get()
        
        print(f"[Channel {channel_idx+1}] Visibility changed to: {is_checked}")

        # Send ON/OFF command
        if self.serial_conn and self.serial_conn.is_open:
            try:
                command = self.channel_commands[channel_idx]["on" if is_checked else "off"]
                # Send command as bytes (device expects raw bytes, not string with newline)
                self.serial_conn.write(command)
                # Flush to ensure command is sent immediately
                self.serial_conn.flush()
                print(f"[Channel {channel_idx+1}] Sent: {command.decode()}")
            except Exception as e:
                print(f"[Channel {channel_idx+1}] Error sending command: {e}")
        else:
            print(f"[Channel {channel_idx+1}] Serial connection is not open.")

        if is_checked:
            print(f"[Channel {channel_idx+1}] Starting thread manager")
            self.channel_thread_manager.start_thread(
                channel_idx,
                self.serial_reader_thread,
                (self.channel_queues,)
            )
        else:
            print(f"[Channel {channel_idx+1}] Stopping thread manager")
            self.channel_thread_manager.stop_thread(channel_idx)

            # Clear data for this channel
            self.live_data[channel_idx]["indices"].clear()
            self.live_data[channel_idx]["digital_values"].clear()
        
        self.update_plot()

    def serial_reader_thread(self, active_channels, queues, stop_event):
        """Single thread that reads all channel data and distributes to respective queues"""
        if not self.serial_conn or not self.serial_conn.is_open:
            print("[Serial Thread] Serial not open. Exiting thread.")
            return
        
        print(f"[DEBUG] Active channels: {active_channels}")
        
        try:
            # Send ON commands for all active channels
            for channel_idx in active_channels:
                command = self.channel_commands[channel_idx]["on"]
                self.serial_conn.write(command)
                self.serial_conn.flush()  # Ensure command is sent immediately
                print(f"[Serial Thread] Sent: {command.decode()} for channel {channel_idx+1}")
                time.sleep(0.1)  # Small delay between commands
            
            buffer = ""
            while not stop_event.is_set():
                if self.serial_conn.in_waiting:
                    char = self.serial_conn.read().decode(errors='ignore')
                    if char == '\n':
                        line = buffer.strip()
                        buffer = ""
                        
                        if line:
                            print(f"[RAW SERIAL] '{line}'")
                        
                        # Skip error messages and status messages
                        if any(keyword in line.lower() for keyword in ['unknown command', 'error', 'already running', 'pwm']):
                            # These are status/error messages, not data - skip them
                            continue
                        
                        # Check for logic analyzer channel patterns
                        # Expected format: "LA_CH1[123]: 1" or "LA_CH1[123]: 0"
                        # Or similar patterns like "CH1[123]: 1" or "IC1[123]: 1"
                        found_match = False
                        for channel_idx in range(4):
                            # Try multiple patterns - order matters, try most specific first
                            patterns = [
                                rf"LA_CH{channel_idx+1}\[(\d+)\]:\s*(\d+)",  # LA_CH1[123]: 1
                                rf"IC{channel_idx+1}\[(\d+)\]:\s*(\d+)",      # IC1[123]: 1
                                rf"CH{channel_idx+1}\[(\d+)\]:\s*(\d+)",       # CH1[123]: 1
                                rf"LA{channel_idx+1}\[(\d+)\]:\s*(\d+)",       # LA1[123]: 1
                                rf"C{channel_idx+1}\[(\d+)\]:\s*(\d+)",        # C1[123]: 1 (short form)
                                rf"LA_CH{channel_idx+1}\[(\d+)\]\s*(\d+)",    # LA_CH1[123] 1 (no colon)
                                rf"IC{channel_idx+1}\[(\d+)\]\s*(\d+)",        # IC1[123] 1 (no colon)
                            ]
                            
                            for pattern in patterns:
                                match = re.search(pattern, line)
                                if match:
                                    found_match = True
                                    try:
                                        index = int(match.group(1))
                                        digital_val = int(match.group(2))
                                        print(f"[Serial Thread] CH{channel_idx+1} Index: {index}, Digital: {digital_val}")
                                        
                                        # Check if we need to clear previous data (new cycle detected)
                                        if hasattr(self, 'last_index') and self.last_index[channel_idx] != -1:
                                            if index <= self.last_index[channel_idx]:
                                                queues[channel_idx].put(('clear', None))
                                                print(f"[Serial Thread] CH{channel_idx+1} New cycle detected, clearing previous data")
                                                self.x_offset = 0
                                        
                                        self.last_index[channel_idx] = index
                                        queues[channel_idx].put((index, digital_val))
                                    except (ValueError, IndexError) as e:
                                        print(f"[Serial Thread] Error parsing data: {e}")
                                    break
                            
                            if found_match:
                                break
                        
                        # Only print debug if it's not a known status message
                        if not found_match and line and not any(keyword in line.lower() for keyword in ['unknown', 'error', 'running', 'pwm', 'ok', 'ready']):
                            print(f"[DEBUG] No pattern matched for line: '{line}'")
                    
                    else:
                        buffer += char
                else:
                    time.sleep(0.001)
                    
        except Exception as e:
            print(f"[Serial Thread] Error: {e}")
        finally:
            # Send OFF commands when thread stops
            for channel_idx in active_channels:
                try:
                    self.serial_conn.write(self.channel_commands[channel_idx]["off"])
                    print(f"[Serial Thread] Sent OFF: {self.channel_commands[channel_idx]['off'].decode()}")
                except:
                    pass

    def read_serial_data(self, channel_idx):
        """Read digital data from serial queue"""
        data_queue = self.channel_queues[channel_idx]
        
        # Process all available data from queue
        while True:
            try:
                data = data_queue.get_nowait()
                
                # Check if it's a clear signal
                if data[0] == 'clear':
                    print(f"[Channel {channel_idx + 1}] Clearing previous data")
                    self.live_data[channel_idx]["indices"].clear()
                    self.live_data[channel_idx]["digital_values"].clear()
                    continue
                
                # Normal data processing
                index, digital_val = data
                
                # Store the raw data
                self.live_data[channel_idx]["indices"].append(index)
                self.live_data[channel_idx]["digital_values"].append(digital_val)
                    
            except queue.Empty:
                break
            except ValueError:
                continue
        
        # Return current stored data
        indices = self.live_data[channel_idx]["indices"]
        digital_values = self.live_data[channel_idx]["digital_values"]
        
        if len(indices) == 0:
            return [], []
        
        return indices, digital_values

    def plot(self):
        """Plot digital signals as step functions"""
        self.ax.clear()
        
        # Recreate freq_text for each channel after clearing axes (they get removed by ax.clear())
        for i in range(4):
            if self.channel_cursors[i]["freq_text"]:
                try:
                    self.channel_cursors[i]["freq_text"].remove()
                except:
                    pass
            self.channel_cursors[i]["freq_text"] = self.ax.text(
                0.02, 0.98 - (i * 0.08), '',
                transform=self.ax.transAxes,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor=self.channels[i]["color"], alpha=0.5),
                visible=False,
                clip_on=False,
                zorder=10,
                fontsize=9
            )
        
        has_visible_channels = False
        has_plotted_data = False

        all_indices = []

        self.latest_data = {}

        for i, channel in enumerate(self.channels):
            if not channel["var_visible"].get():
                continue

            has_visible_channels = True

            # Check if file data is available, otherwise use live data
            if channel.get("file_data") is not None:
                # Use file data - plot voltage waveforms
                file_data = channel["file_data"]
                indices = file_data["indices"]
                voltage_values = file_data["voltage_values"]
                
                # Store for hover display
                self.latest_data[i] = (indices, voltage_values)
                all_indices.extend(indices)
                
                # Plot continuous voltage waveform
                self.ax.plot(
                    indices, voltage_values,
                    label=channel['name'],
                    color=channel["color"],
                    linewidth=2
                )
                has_plotted_data = True
            else:
                # Use live serial data - convert to voltage (0V or 3.3V)
                indices, digital_values = self.read_serial_data(i)
                
                if len(indices) == 0:
                    continue
                
                # Convert digital (0/1) to voltage (0V/3.3V)
                voltage_values = [3.3 if val > 0 else 0.0 for val in digital_values]
                
                # Store for hover display
                self.latest_data[i] = (indices, voltage_values)
                all_indices.extend(indices)
                
                # Create step function for digital signals
                step_values = []
                step_indices = []
                
                for j in range(len(indices)):
                    val = voltage_values[j]
                    idx = indices[j]
                    
                    if j == 0:
                        step_indices.append(idx)
                        step_values.append(val)
                    else:
                        prev_idx = indices[j-1]
                        step_indices.append(prev_idx)
                        step_values.append(val)
                        step_indices.append(idx)
                        step_values.append(val)
                
                self.ax.plot(
                    step_indices, step_values,
                    label=channel['name'],
                    color=channel["color"],
                    linewidth=2,
                    drawstyle='steps-post'
                )
                has_plotted_data = True

        # Determine if we're using file data (check if any channel has file data)
        using_file_data = any(ch.get("file_data") is not None and ch["var_visible"].get() for ch in self.channels)
        
        if not has_visible_channels:
            # No channels visible - show empty plot
            self.ax.set_xlim(self.x_offset, self.x_offset + self.fixed_x_range)
            self.ax.set_ylim(0, 3.3)
            self.ax.set_xlabel("Time (s)" if using_file_data else "Sample Index")
            self.ax.set_ylabel("Voltage (V)")
            self.ax.set_title("Logic Analyzer - No Active Channels")
            self.ax.grid(True, alpha=0.3)
            self.canvas.draw_idle()
            return
        
        # Auto-scroll X-axis (always enabled)
        if all_indices:
            max_index = max(all_indices)
            min_index = min(all_indices)
            
            if using_file_data:
                # For file data, show full range or auto-scale
                if max_index - min_index > 0:
                    self.x_offset = min_index
                    self.fixed_x_range = (max_index - min_index) * 1.1  # 10% padding
            else:
                # For live data, use scrolling window
                if min_index < 10:
                    self.x_offset = 0
                elif max_index > self.x_offset + self.fixed_x_range * 0.8:
                    self.x_offset = max_index - self.fixed_x_range * 0.2

        # Set axis limits - Y-axis from 0V to 3.3V
        self.ax.set_xlim(self.x_offset, self.x_offset + self.fixed_x_range)
        self.ax.set_ylim(0, 3.3)
        
        # Set appropriate X-axis label based on data source
        x_label = "Time (s)" if using_file_data else "Sample Index"
        self.ax.set_xlabel(x_label)
        self.ax.set_ylabel("Voltage (V)")
        self.ax.set_title("Logic Analyzer - Voltage Waveforms")
        self.ax.grid(True, alpha=0.3)
        
        # Only show legend if we actually plotted data
        if has_plotted_data:
            self.ax.legend(loc='upper right')
        
        # Redraw cursors for each channel if they exist and are enabled
        for channel_idx in range(4):
            cursors = self.channel_cursors[channel_idx]
            
            # Only redraw cursors if they're enabled for this channel
            if not cursors["enabled"]:
                continue
            
            channel_color = self.channels[channel_idx]["color"]
            y_max = self.ax.get_ylim()[1]
            
            # Redraw cursor1
            if cursors["cursor1_x"] is not None and len(cursors["clicks"]) >= 1:
                try:
                    if cursors["cursor1"]:
                        cursors["cursor1"].remove()
                except:
                    pass
                cursors["cursor1"] = self.ax.axvline(cursors["cursor1_x"], color=channel_color, linestyle='--', linewidth=2, visible=True)
                try:
                    if cursors["label1"]:
                        cursors["label1"].remove()
                except:
                    pass
                cursors["label1"] = self.ax.text(
                    cursors["cursor1_x"], y_max * (0.95 - channel_idx * 0.05), f'CH{channel_idx+1} T1={cursors["cursor1_x"]:.4f}s',
                    transform=self.ax.transData,
                    color=channel_color, backgroundcolor='white',
                    bbox=dict(facecolor='white', alpha=0.8, boxstyle='round'),
                    horizontalalignment='center',
                    verticalalignment='top',
                    fontsize=8
                )
            
            # Redraw cursor2
            if cursors["cursor2_x"] is not None and len(cursors["clicks"]) >= 2:
                try:
                    if cursors["cursor2"]:
                        cursors["cursor2"].remove()
                except:
                    pass
                cursors["cursor2"] = self.ax.axvline(cursors["cursor2_x"], color=channel_color, linestyle='--', linewidth=2, visible=True)
                try:
                    if cursors["label2"]:
                        cursors["label2"].remove()
                except:
                    pass
                cursors["label2"] = self.ax.text(
                    cursors["cursor2_x"], y_max * (0.90 - channel_idx * 0.05), f'CH{channel_idx+1} T2={cursors["cursor2_x"]:.4f}s',
                    transform=self.ax.transData,
                    color=channel_color, backgroundcolor='white',
                    bbox=dict(facecolor='white', alpha=0.8, boxstyle='round'),
                    horizontalalignment='center',
                    verticalalignment='top',
                    fontsize=8
                )
                # Recalculate frequency for this channel
                self.calculate_frequency(channel_idx)
        
        self.canvas.draw_idle()

    def update_plot(self, event=None):
        self.plot()

    def toggle_channel_cursor(self, channel_idx):
        """Toggle cursor functionality for a specific channel"""
        enabled = self.channels[channel_idx]["var_cursor_enabled"].get()
        self.channel_cursors[channel_idx]["enabled"] = enabled
        
        if not enabled:
            # Clear cursors for this channel when disabled
            self.clear_channel_cursors(channel_idx)
        else:
            # When enabled, update the plot to show any existing cursors
            self.plot()
        print(f"[Cursor CH{channel_idx+1}] {'Enabled' if enabled else 'Disabled'}")
    
    def toggle_cursor_enable(self):
        """Toggle cursor functionality for frequency calculation - DEPRECATED, use toggle_channel_cursor instead"""
        # This method is kept for backward compatibility but should not be used
        pass

    def start_continuous_plotting(self):
        """Start continuous plotting in a separate thread"""
        def continuous_plot():
            while True:
                try:
                    if self.continuous_plotting_enabled and any(ch["var_visible"].get() for ch in self.channels):
                        self.after_idle(self.update_plot)
                    time.sleep(0.1)  # Update every 100ms
                except Exception as e:
                    print(f"[Continuous Plot] Error: {e}")
                    time.sleep(1)
        
        plot_thread = Thread(target=continuous_plot, daemon=True)
        plot_thread.start()

    def on_mouse_move(self, event):
        """Handle mouse hover to show voltage values"""
        if event.inaxes == self.ax and event.xdata is not None and event.ydata is not None:
            x_val = event.xdata
            y_val = event.ydata

            # Find which channel the mouse is closest to based on X position
            channel_idx = -1
            min_distance = float('inf')
            
            for i, channel in enumerate(self.channels):
                if not channel["var_visible"].get() or i not in self.latest_data:
                    continue
                
                indices, voltage_values = self.latest_data[i]
                if not indices or not voltage_values:
                    continue
                
                # Find closest point on this channel's waveform
                idx = min(range(len(indices)), key=lambda j: abs(indices[j] - x_val))
                distance = abs(voltage_values[idx] - y_val)
                
                # Also check distance in X direction
                x_distance = abs(indices[idx] - x_val)
                total_distance = (distance ** 2 + (x_distance * 0.1) ** 2) ** 0.5  # Weight X distance less
                
                if total_distance < min_distance:
                    min_distance = total_distance
                    channel_idx = i

            if channel_idx >= 0 and channel_idx in self.latest_data:
                indices, voltage_values = self.latest_data[channel_idx]
                
                if indices and voltage_values:
                    # Find closest point
                    idx = min(range(len(indices)), key=lambda i: abs(indices[i] - x_val))
                    nearest_index = indices[idx]
                    nearest_voltage = voltage_values[idx]
                    
                    # Check if using file data (time-based) or live data (index-based)
                    using_file = self.channels[channel_idx].get("file_data") is not None
                    
                    # Only show if mouse is close to the waveform
                    voltage_threshold = 0.1  # 100mV threshold
                    if abs(nearest_voltage - y_val) < voltage_threshold:
                        if using_file:
                            # Show time and voltage
                            self.coord_label.config(
                                text=f"Time: {nearest_index:.4f} s, Voltage: {nearest_voltage:.3f} V ({self.channels[channel_idx]['name']})"
                            )
                        else:
                            # Show index and voltage
                            self.coord_label.config(
                                text=f"Index: {nearest_index}, Voltage: {nearest_voltage:.3f} V ({self.channels[channel_idx]['name']})"
                            )
                    else:
                        self.coord_label.config(text="Time: ---, Voltage: ---")
                else:
                    self.coord_label.config(text="Time: ---, Voltage: ---")
            else:
                self.coord_label.config(text="Time: ---, Voltage: ---")
        else:
            self.coord_label.config(text="Time: ---, Voltage: ---")
    
    def get_channel_at_position(self, x_pos, y_pos=None):
        """Find which channel is closest to the given position (considers both X and Y)"""
        channel_idx = -1
        min_distance = float('inf')
        
        for i, channel in enumerate(self.channels):
            if not channel["var_visible"].get() or i not in self.latest_data:
                continue
            
            indices, voltage_values = self.latest_data[i]
            if not indices or not voltage_values:
                continue
            
            # Find closest point on this channel's waveform
            idx = min(range(len(indices)), key=lambda j: abs(indices[j] - x_pos))
            x_distance = abs(indices[idx] - x_pos)
            
            # If Y position is provided, also consider voltage distance
            if y_pos is not None:
                voltage_at_point = voltage_values[idx]
                y_distance = abs(voltage_at_point - y_pos)
                # Combine X and Y distances (weight Y less since waveforms can overlap)
                total_distance = (x_distance ** 2 + (y_distance * 0.1) ** 2) ** 0.5
            else:
                # Only use X distance if Y is not provided
                total_distance = x_distance
            
            if total_distance < min_distance:
                min_distance = total_distance
                channel_idx = i
        
        return channel_idx
    
    def on_click(self, event):
        """Handle mouse clicks for cursor placement and frequency measurement - per channel"""
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        
        # Left click to place cursors
        if event.button == 1:
            x = event.xdata
            y = event.ydata
            
            # Find which channel this cursor is on (use both X and Y position)
            channel_idx = self.get_channel_at_position(x, y)
            if channel_idx < 0:
                # If no channel found, try to use first visible channel
                visible_channels = [i for i, ch in enumerate(self.channels) if ch["var_visible"].get()]
                if visible_channels:
                    channel_idx = visible_channels[0]
                else:
                    return  # No visible channels
            
            # Check if cursors are enabled for this channel
            if not self.channel_cursors[channel_idx]["enabled"]:
                return
            
            cursors = self.channel_cursors[channel_idx]
            channel_color = self.channels[channel_idx]["color"]
            
            # Clear cursors for this channel if we already have 2
            if len(cursors["clicks"]) >= 2:
                self.clear_channel_cursors(channel_idx)
            
            # Add cursor position for this channel
            cursors["clicks"].append(x)
            
            # Place first cursor for this channel
            if len(cursors["clicks"]) == 1:
                cursors["cursor1_x"] = x
                if cursors["cursor1"]:
                    cursors["cursor1"].remove()
                cursors["cursor1"] = self.ax.axvline(x, color=channel_color, linestyle='--', linewidth=2, visible=True)
                
                # Add label
                if cursors["label1"]:
                    cursors["label1"].remove()
                y_max = self.ax.get_ylim()[1]
                cursors["label1"] = self.ax.text(
                    x, y_max * (0.95 - channel_idx * 0.05), f'CH{channel_idx+1} T1={x:.4f}s',
                    transform=self.ax.transData,
                    color=channel_color, backgroundcolor='white',
                    bbox=dict(facecolor='white', alpha=0.8, boxstyle='round'),
                    horizontalalignment='center',
                    verticalalignment='top',
                    fontsize=8
                )
            
            # Place second cursor and calculate frequency for this channel
            elif len(cursors["clicks"]) == 2:
                cursors["cursor2_x"] = x
                
                # Ensure cursor1 is still visible (redraw it if needed)
                if cursors["cursor1_x"] is not None:
                    if cursors["cursor1"]:
                        cursors["cursor1"].remove()
                    cursors["cursor1"] = self.ax.axvline(cursors["cursor1_x"], color=channel_color, linestyle='--', linewidth=2, visible=True)
                    y_max = self.ax.get_ylim()[1]
                    if cursors["label1"]:
                        cursors["label1"].remove()
                    cursors["label1"] = self.ax.text(
                        cursors["cursor1_x"], y_max * (0.95 - channel_idx * 0.05), f'CH{channel_idx+1} T1={cursors["cursor1_x"]:.4f}s',
                        transform=self.ax.transData,
                        color=channel_color, backgroundcolor='white',
                        bbox=dict(facecolor='white', alpha=0.8, boxstyle='round'),
                        horizontalalignment='center',
                        verticalalignment='top',
                        fontsize=8
                    )
                
                # Place cursor2
                if cursors["cursor2"]:
                    cursors["cursor2"].remove()
                cursors["cursor2"] = self.ax.axvline(x, color=channel_color, linestyle='--', linewidth=2, visible=True)
                
                # Add label
                if cursors["label2"]:
                    cursors["label2"].remove()
                y_max = self.ax.get_ylim()[1]
                cursors["label2"] = self.ax.text(
                    x, y_max * (0.90 - channel_idx * 0.05), f'CH{channel_idx+1} T2={x:.4f}s',
                    transform=self.ax.transData,
                    color=channel_color, backgroundcolor='white',
                    bbox=dict(facecolor='white', alpha=0.8, boxstyle='round'),
                    horizontalalignment='center',
                    verticalalignment='top',
                    fontsize=8
                )
                
                # Calculate period and frequency for this channel
                self.calculate_frequency(channel_idx)
            
            self.canvas.draw_idle()
        
        # Right click to clear cursors for the channel under the cursor
        elif event.button == 3:
            x = event.xdata
            y = event.ydata
            channel_idx = self.get_channel_at_position(x, y)
            if channel_idx >= 0:
                self.clear_channel_cursors(channel_idx)
            else:
                # Clear all cursors if no specific channel
                self.clear_all_cursors()
    
    def calculate_frequency(self, channel_idx):
        """Calculate frequency from cursor positions for a specific channel: f = 1/T"""
        cursors = self.channel_cursors[channel_idx]
        if len(cursors["clicks"]) == 2:
            t1, t2 = cursors["clicks"]
            period = abs(t2 - t1)  # Period T in seconds
            
            if period > 0:
                frequency = 1.0 / period  # Frequency f = 1/T
                
                # Update frequency label for this channel
                channel_name = self.channels[channel_idx]["name"]
                self.freq_labels[channel_idx].config(
                    text=f"{channel_name}: Frequency: {frequency:.4f} Hz, Period: {period:.4f} s"
                )
                
                # Update plot text for this channel
                if cursors["freq_text"]:
                    mid_x = (t1 + t2) / 2
                    y_max = self.ax.get_ylim()[1]
                    
                    cursors["freq_text"].set_text(
                        f'CH{channel_idx+1}:\n'
                        f'Period (T) = {period:.4f} s\n'
                        f'Frequency (f) = {frequency:.4f} Hz\n'
                        f'f = 1/T'
                    )
                    cursors["freq_text"].set_position((mid_x, y_max * (0.85 - channel_idx * 0.08)))
                    cursors["freq_text"].set_transform(self.ax.transData)
                    cursors["freq_text"].set_visible(True)
                
                print(f"[Frequency CH{channel_idx+1}] Period: {period:.4f} s, Frequency: {frequency:.4f} Hz")
            else:
                channel_name = self.channels[channel_idx]["name"]
                self.freq_labels[channel_idx].config(text=f"{channel_name}: Frequency: ∞ Hz, Period: 0.0000 s")
                if cursors["freq_text"]:
                    cursors["freq_text"].set_visible(False)
            
            self.canvas.draw_idle()
    
    def clear_channel_cursors(self, channel_idx):
        """Clear cursors and measurements for a specific channel"""
        cursors = self.channel_cursors[channel_idx]
        if cursors["cursor1"]:
            try:
                cursors["cursor1"].remove()
            except:
                pass
            cursors["cursor1"] = None
        if cursors["cursor2"]:
            try:
                cursors["cursor2"].remove()
            except:
                pass
            cursors["cursor2"] = None
        if cursors["label1"]:
            try:
                cursors["label1"].remove()
            except:
                pass
            cursors["label1"] = None
        if cursors["label2"]:
            try:
                cursors["label2"].remove()
            except:
                pass
            cursors["label2"] = None
        if cursors["freq_text"]:
            cursors["freq_text"].set_visible(False)
        
        cursors["clicks"] = []
        cursors["cursor1_x"] = None
        cursors["cursor2_x"] = None
        channel_name = self.channels[channel_idx]["name"]
        self.freq_labels[channel_idx].config(text=f"{channel_name}: Frequency: --- Hz, Period: --- s")
        self.canvas.draw_idle()
    
    def clear_all_cursors(self):
        """Clear all cursors and measurements for all channels"""
        for channel_idx in range(4):
            self.clear_channel_cursors(channel_idx)

    def take_sample(self):
        """Capture a snapshot of current data from all active channels"""
        timestamp = datetime.now()
        captured_channels = []
        
        for i in range(4):
            if self.channels[i]["var_visible"].get():
                # Make a deep copy of current data
                indices = self.live_data[i]["indices"].copy()
                digital_values = self.live_data[i]["digital_values"].copy()
                
                if len(indices) > 0:
                    self.sampled_data[i]["indices"] = indices
                    self.sampled_data[i]["digital_values"] = digital_values
                    self.sampled_data[i]["timestamp"] = timestamp
                    captured_channels.append(i + 1)
        
        if captured_channels:
            timestamp_str = timestamp.strftime("%Y-%m-%d %H:%M:%S")
            messagebox.showinfo(
                "Sample Captured",
                f"Sample captured successfully!\n\n"
                f"Timestamp: {timestamp_str}\n"
                f"Channels: {', '.join([f'CH{i}' for i in captured_channels])}\n"
                f"Total data points: {sum(len(self.sampled_data[i]['indices']) for i in range(4) if self.sampled_data[i]['indices'])}"
            )
            print(f"[Sample] Captured data from channels: {captured_channels} at {timestamp_str}")
        else:
            messagebox.showwarning(
                "No Data",
                "No active channels with data to capture.\n\n"
                "Please enable at least one channel and wait for data to be received."
            )

    def export_data(self):
        """Export data to separate CSV files for each channel"""
        # First check if we have sampled data, otherwise use live data
        use_sampled = any(len(self.sampled_data[i]["indices"]) > 0 for i in range(4))
        use_live = any(len(self.live_data[i]["indices"]) > 0 for i in range(4))
        
        # Determine which data source to use
        if use_sampled:
            # Use sampled data if available
            data_source = self.sampled_data
            data_type = "sampled"
        elif use_live:
            # Use live data if no sampled data
            data_source = self.live_data
            data_type = "live"
            # Automatically capture current live data for export
            timestamp = datetime.now()
            for i in range(4):
                if len(self.live_data[i]["indices"]) > 0:
                    data_source[i] = {
                        "indices": self.live_data[i]["indices"].copy(),
                        "digital_values": self.live_data[i]["digital_values"].copy(),
                        "timestamp": timestamp
                    }
        else:
            # No data available at all
            messagebox.showwarning(
                "No Data",
                "No data available to export.\n\n"
                "Please enable at least one channel and wait for data to be received."
            )
            return
        
        # Get list of channels with data
        channels_with_data = [i for i in range(4) if len(data_source[i]["indices"]) > 0]
        
        if not channels_with_data:
            messagebox.showwarning("No Data", "No data available to export.")
            return
        
        # Ask user for directory to save files
        save_dir = filedialog.askdirectory(
            title="Select Directory to Save CSV Files"
        )
        
        if not save_dir:
            return  # User cancelled
        
        # Generate base timestamp for all files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        export_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        exported_files = []
        total_points = 0
        errors = []
        
        try:
            # Create a separate CSV file for each channel
            for i in channels_with_data:
                channel_name = self.channels[i]["name"]
                channel_num = i + 1
                
                # Generate filename: Channel1_20240101_120000.csv
                filename = f"Channel{channel_num}_{timestamp}.csv"
                file_path = os.path.join(save_dir, filename)
                
                try:
                    with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                        writer = csv.writer(csvfile)
                        
                        # Write header
                        writer.writerow(["Logic Analyzer Data Export"])
                        writer.writerow([f"Channel: {channel_name}"])
                        writer.writerow([f"Export Date: {export_timestamp}"])
                        writer.writerow([f"Data Type: {data_type.title()} Data"])
                        
                        timestamp_str = data_source[i]["timestamp"].strftime("%Y-%m-%d %H:%M:%S") if data_source[i].get("timestamp") else export_timestamp
                        writer.writerow([f"Sample Time: {timestamp_str}"])
                        writer.writerow([])
                        
                        # Write column headers
                        writer.writerow(["Index", "Digital Value", "State"])
                        
                        # Write data
                        indices = data_source[i]["indices"]
                        digital_values = data_source[i]["digital_values"]
                        
                        for idx, val in zip(indices, digital_values):
                            state = "HIGH" if val > 0 else "LOW"
                            writer.writerow([idx, val, state])
                        
                        # Write summary at the end
                        writer.writerow([])
                        writer.writerow(["Summary"])
                        writer.writerow([f"Total Data Points: {len(indices)}"])
                        writer.writerow([f"High States: {sum(1 for v in digital_values if v > 0)}"])
                        writer.writerow([f"Low States: {sum(1 for v in digital_values if v == 0)}"])
                    
                    exported_files.append(filename)
                    total_points += len(indices)
                    print(f"[Export] Channel {channel_num} exported to: {file_path}")
                    
                except Exception as e:
                    error_msg = f"Failed to export {channel_name}: {str(e)}"
                    errors.append(error_msg)
                    print(f"[Export] Error exporting {channel_name}: {e}")
            
            # Show success message
            if exported_files:
                success_msg = f"Data exported successfully!\n\n"
                success_msg += f"Directory: {save_dir}\n"
                success_msg += f"Files created: {len(exported_files)}\n"
                success_msg += f"Total data points: {total_points}\n\n"
                success_msg += "Files:\n"
                for filename in exported_files:
                    success_msg += f"  • {filename}\n"
                
                if errors:
                    success_msg += f"\nWarnings:\n"
                    for error in errors:
                        success_msg += f"  • {error}\n"
                
                messagebox.showinfo("Export Successful", success_msg)
            
            if errors and not exported_files:
                # All exports failed
                error_msg = "Failed to export all files:\n\n"
                for error in errors:
                    error_msg += f"  • {error}\n"
                messagebox.showerror("Export Error", error_msg)
            
        except Exception as e:
            messagebox.showerror(
                "Export Error",
                f"Failed to export data:\n{str(e)}"
            )
            print(f"[Export] Error: {e}")

    def destroy(self):
        """Clean up resources when the logic analyzer is destroyed"""
        try:
            self.continuous_plotting_enabled = False
            
            if hasattr(self, 'channel_thread_manager'):
                self.channel_thread_manager.stop_all_threads()
            
            if hasattr(self, 'fig'):
                plt.close(self.fig)
            
            super().destroy()
        except Exception as e:
            print(f"Error during logic analyzer cleanup: {e}")
            super().destroy()

