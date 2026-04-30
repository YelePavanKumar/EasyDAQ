import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import re

class I2CProtocolManager(tk.Frame):
    """
    EASYDAQ I2C Protocol Manager
    Following ASCII-based I2C protocol specification.
    """
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent, bg="#1e1e1e")
        self.serial_conn = serial_conn
        self.reading = False
        self.read_thread = None
        self.found_devices = []
        self.selected_device = tk.StringVar()
        self.engine_status = tk.StringVar(value="System Ready")
        self.lcd_initialized = False  # Track if LCD has been initialized
        
        self.setup_ui()
        
        if self.serial_conn and self.serial_conn.is_open:
            self.start_reading()
            # Initial Status Check
            self.send_command("I2C:STAT")

    def setup_ui(self):
        # Main Layout: Two columns
        self.grid_columnconfigure(0, weight=1, minsize=280)  # Left: Device Discovery
        self.grid_columnconfigure(1, weight=2)  # Right: Operations
        self.grid_rowconfigure(0, weight=1)

        # Style Configuration
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook", background="#1e1e1e", borderwidth=0)
        style.configure("TNotebook.Tab", background="#2d2d2d", foreground="white", padding=[15, 5], font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#00BCD4")], foreground=[("selected", "black")])

        # --- LEFT PANEL: Discovery & Devices ---
        left_panel = tk.Frame(self, bg="#1e1e1e", padx=15, pady=15)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 1))
        
        # Border
        sep = tk.Frame(self, bg="#333333", width=2)
        sep.grid(row=0, column=0, sticky="nse")

        # Header
        header = tk.Label(left_panel, text="DISCOVERY", font=("Segoe UI", 14, "bold"), 
                         bg="#1e1e1e", fg="#00BCD4")
        header.pack(fill="x", pady=(0, 20))

        # Buttons Frame
        btn_frame = tk.Frame(left_panel, bg="#1e1e1e")
        btn_frame.pack(fill="x", pady=5)

        self.scan_btn = tk.Button(btn_frame, text="🔍 SCAN BUS", command=self.perform_scan,
                            bg="#00796B", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), 
                            height=2, cursor="hand2", activebackground="#00897B")
        self.scan_btn.pack(side="left", padx=2, expand=True, fill="x")

        self.stat_btn = tk.Button(btn_frame, text="📊 STAT", command=lambda: self.send_command("I2C:STAT"),
                            bg="#455A64", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), 
                            height=2, cursor="hand2", activebackground="#546E7A")
        self.stat_btn.pack(side="left", padx=2, expand=True, fill="x")

        # Status Display
        self.status_container = tk.LabelFrame(left_panel, text="Engine Status", font=("Segoe UI", 8, "bold"),
                                            bg="#1e1e1e", fg="#90A4AE", labelanchor="n", pady=5)
        self.status_container.pack(fill="x", pady=15)
        
        self.status_label = tk.Label(self.status_container, textvariable=self.engine_status, font=("Consolas", 9),
                               bg="#1e1e1e", fg="#8BC34A", pady=5, justify="center")
        self.status_label.pack(fill="x")

        # Device Listbox
        list_label = tk.Label(left_panel, text="Connected Devices:", font=("Segoe UI", 10, "bold"), 
                             bg="#1e1e1e", fg="white")
        list_label.pack(fill="x", pady=(10, 5), anchor="w")

        list_frame = tk.Frame(left_panel, bg="#263238", bd=1, relief="flat")
        list_frame.pack(fill="both", expand=True)

        self.device_listbox = tk.Listbox(list_frame, bg="#212121", fg="#00BCD4", 
                                        font=("Consolas", 12, "bold"), borderwidth=0, 
                                        highlightthickness=0, selectbackground="#00BCD4",
                                        selectforeground="black", activestyle="none")
        self.device_listbox.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.device_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.device_listbox.config(yscrollcommand=scrollbar.set)
        
        self.device_listbox.bind('<<ListboxSelect>>', self.on_device_select)

        # Identify Button
        id_btn = tk.Button(left_panel, text="Identify Device", command=self.identify_device,
                          bg="#673AB7", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), height=2)
        id_btn.pack(fill="x", pady=(15, 0))


        # --- RIGHT PANEL: Operations ---
        right_panel = tk.Frame(self, bg="#1e1e1e", padx=15, pady=15)
        right_panel.grid(row=0, column=1, sticky="nsew")

        # Header
        op_header = tk.Label(right_panel, text="OPERATIONS", font=("Segoe UI", 14, "bold"), 
                            bg="#1e1e1e", fg="#FF9800")
        op_header.pack(fill="x", pady=(0, 20))

        # Notebook for operations
        self.op_notebook = ttk.Notebook(right_panel)
        self.op_notebook.pack(fill="both", expand=True)

        # Tab 1: Manual Control
        manual_tab = tk.Frame(self.op_notebook, bg="#2d2d2d", pady=20, padx=20)
        self.op_notebook.add(manual_tab, text=" ⚙️ BASIC R/W ")
        self.setup_manual_tab(manual_tab)

        # Tab 2: LCD Control
        lcd_tab = tk.Frame(self.op_notebook, bg="#2d2d2d", pady=20, padx=20)
        self.op_notebook.add(lcd_tab, text=" 📟 LCD CONTROL ")
        self.setup_lcd_tab(lcd_tab)

        # --- LOG PANEL ---
        log_frame = tk.Frame(right_panel, bg="#1e1e1e")
        log_frame.pack(fill="x", pady=(20, 0))

        tk.Label(log_frame, text="PROTOCOL LOG", font=("Segoe UI", 9, "bold"), 
                 bg="#1e1e1e", fg="#90A4AE").pack(side="left")
        
        tk.Button(log_frame, text="Clear Log", font=("Segoe UI", 8), bg="#455A64", fg="white",
                  relief="flat", command=lambda: self.log_text.delete(1.0, tk.END)).pack(side="right")

        log_container = tk.Frame(right_panel, bg="#000000", bd=1, relief="solid")
        log_container.pack(fill="x", pady=(5, 0))

        self.log_text = tk.Text(log_container, height=10, bg="#000000", fg="#00FF00", 
                               font=("Consolas", 10), borderwidth=0, padx=10, pady=10)
        self.log_text.pack(fill="x")

    def setup_manual_tab(self, parent):
        # Entry Style
        entry_kwargs = {"bg": "#1e1e1e", "fg": "#00BCD4", "insertbackground": "white", 
                        "font": ("Consolas", 12), "relief": "flat", "borderwidth": 5}

        # Grid for entries
        grid_frame = tk.Frame(parent, bg="#2d2d2d")
        grid_frame.pack(fill="x")

        # Target Address
        tk.Label(grid_frame, text="Target Address:", bg="#2d2d2d", fg="white", font=("Segoe UI", 10)).grid(row=0, column=0, sticky="w", pady=10)
        self.addr_entry = tk.Entry(grid_frame, textvariable=self.selected_device, **entry_kwargs, width=15)
        self.addr_entry.grid(row=0, column=1, sticky="w", padx=20)
        tk.Label(grid_frame, text="e.g. 0x27", bg="#2d2d2d", fg="#90A4AE", font=("Segoe UI", 8)).grid(row=0, column=2, sticky="w")

        # Register Pointer
        tk.Label(grid_frame, text="Register / Command:", bg="#2d2d2d", fg="white", font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=10)
        self.reg_entry = tk.Entry(grid_frame, **entry_kwargs, width=15)
        self.reg_entry.grid(row=1, column=1, sticky="w", padx=20)
        tk.Label(grid_frame, text="e.g. 0x01", bg="#2d2d2d", fg="#90A4AE", font=("Segoe UI", 8)).grid(row=1, column=2, sticky="w")

        # Data / Count
        tk.Label(grid_frame, text="Data / Byte Count:", bg="#2d2d2d", fg="white", font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w", pady=10)
        self.data_entry = tk.Entry(grid_frame, **entry_kwargs, width=30)
        self.data_entry.grid(row=2, column=1, sticky="w", padx=20, columnspan=2)
        tk.Label(grid_frame, text="Space separated hex values", bg="#2d2d2d", fg="#90A4AE", font=("Segoe UI", 8)).grid(row=3, column=1, sticky="w", padx=20)

        # Action Buttons
        btn_container = tk.Frame(parent, bg="#2d2d2d")
        btn_container.pack(fill="x", pady=30)

        # Primary Action: SEND (General Purpose)
        send_btn = tk.Button(btn_container, text="🚀 SEND RAW WRITE (W)", command=self.do_w,
                           bg="#00BCD4", fg="black", relief="flat", font=("Segoe UI", 11, "bold"), height=2)
        send_btn.pack(side="left", expand=True, fill="x", padx=5)

        # Secondary Actions
        sec_btn_frame = tk.Frame(parent, bg="#2d2d2d")
        sec_btn_frame.pack(fill="x")

        wr_btn = tk.Button(sec_btn_frame, text="Set Register (WR)", command=self.do_wr,
                         bg="#455A64", fg="white", relief="flat", font=("Segoe UI", 9), height=1)
        wr_btn.pack(side="left", expand=True, fill="x", padx=2)

        r_btn = tk.Button(sec_btn_frame, text="Read Bytes (R)", command=self.do_r,
                        bg="#455A64", fg="white", relief="flat", font=("Segoe UI", 9), height=1)
        r_btn.pack(side="left", expand=True, fill="x", padx=2)

        # Pin Mapping Profile
        tk.Label(parent, text="Hardware Pin Mapping Profile:", bg="#2d2d2d", fg="white", font=("Segoe UI", 9, "bold")).pack(pady=(10, 0))
        self.pin_profile = tk.StringVar(value="Standard (RS=0, EN=2, BL=3)")
        profiles = ["Standard (RS=0, EN=2, BL=3)", "Alt Mode (RS=4, EN=6, BL=7)"]
        self.profile_menu = ttk.Combobox(parent, textvariable=self.pin_profile, values=profiles, state="readonly", font=("Segoe UI", 9))
        self.profile_menu.pack(fill="x", pady=5)
        
        tk.Label(parent, text="Note: Most backpacks use Standard.", bg="#2d2d2d", fg="#90A4AE", font=("Segoe UI", 8)).pack()

    def setup_lcd_tab(self, parent):
        # LCD Visualization Mockup
        lcd_visual = tk.Frame(parent, bg="#002B36", bd=10, relief="sunken")
        lcd_visual.pack(fill="x", pady=(0, 20))
        
        self.lcd_disp1 = tk.Label(lcd_visual, text="EASYDAQ I2C LCD", font=("Consolas", 16), 
                                 bg="#002B36", fg="#859900", anchor="w")
        self.lcd_disp1.pack(fill="x")
        
        self.lcd_disp2 = tk.Label(lcd_visual, text="READY...", font=("Consolas", 16), 
                                 bg="#002B36", fg="#859900", anchor="w")
        self.lcd_disp2.pack(fill="x")

        # Controls
        ctrl_frame = tk.Frame(parent, bg="#2d2d2d")
        ctrl_frame.pack(fill="both", expand=True)

        # Buttons
        lib_frame = tk.Frame(ctrl_frame, bg="#2d2d2d")
        lib_frame.pack(fill="x", pady=10)

        tk.Button(lib_frame, text="Initialize (4-bit)", command=self.lcd_init,
                 bg="#2E7D32", fg="white", relief="flat", width=15).pack(side="left", padx=5)
        
        tk.Button(lib_frame, text="Clear Screen", command=self.lcd_clear,
                 bg="#7B1FA2", fg="white", relief="flat", width=15).pack(side="left", padx=5)

        tk.Button(lib_frame, text="TEST ALL PIXELS", command=self.lcd_test_blocks,
                 bg="#CFD8DC", fg="black", relief="flat", width=15).pack(side="left", padx=5)
        
        self.bl_state = True
        self.bl_btn = tk.Button(lib_frame, text="Backlight: ON", command=self.lcd_toggle_bl,
                              bg="#FBC02D", fg="black", relief="flat", width=15)
        self.bl_btn.pack(side="left", padx=5)

        tk.Button(lib_frame, text="FLICKER TEST (Blink 5x)", command=self.test_backlight,
                 bg="#EF5350", fg="white", relief="flat", width=20).pack(side="left", padx=5)

        # Text Input
        tk.Label(ctrl_frame, text="Write Text:", bg="#2d2d2d", fg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 5))
        
        self.lcd_text_entry = tk.Entry(ctrl_frame, bg="#1e1e1e", fg="#00BCD4", font=("Consolas", 12), relief="flat", insertbackground="white", borderwidth=5)
        self.lcd_text_entry.pack(fill="x", pady=2)
        self.lcd_text_entry.insert(0, "EASYDAQ SYSTEMS")

        tk.Button(ctrl_frame, text="PRINT TO LCD", command=self.lcd_print,
                 bg="#FF9800", fg="black", font=("Segoe UI", 11, "bold"), relief="flat", height=2).pack(fill="x", pady=15)

    def _get_masks(self):
        """Returns (RS_MASK, EN_MASK, BL_MASK, DATA_SHIFT) based on profile"""
        profile = self.pin_profile.get()
        if "Alt Mode" in profile:
            # Alternate mapping: RS=4, EN=6, BL=7, Data=P0-P3
            return 0x10, 0x40, 0x80, -4
        else:
            # Standard mapping: RS=0, EN=2, BL=3, Data=P4-P7
            return 0x01, 0x04, 0x08, 0

    def _lcd_write_nibble(self, addr, nibble, mode=0):
        """Sends a nibble to the LCD using 3-step pulse for signal integrity"""
        RS_MASK, EN_MASK, BL_MASK, DATA_SHIFT = self._get_masks()
        
        bl = BL_MASK if self.bl_state else 0
        rs = RS_MASK if mode else 0
        
        # Prepare value: Align 4 bits of data
        if DATA_SHIFT >= 0:
            val = (nibble & 0xF0) | bl | rs
        else:
            val = (nibble >> 4) | bl | rs
        
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        
        # Setup -> Pulse -> Latch
        self.send_command(f"I2C:W {clean_addr} 0x{val & ~EN_MASK:02X}")
        time.sleep(0.02)
        self.send_command(f"I2C:W {clean_addr} 0x{val | EN_MASK:02X}")
        time.sleep(0.02)
        self.send_command(f"I2C:W {clean_addr} 0x{val & ~EN_MASK:02X}")
        time.sleep(0.04)

    def _lcd_send_byte(self, addr, byte, mode=0):
        """Sends a full 8-bit byte as two 4-bit nibbles"""
        self._lcd_write_nibble(addr, byte & 0xF0, mode)
        self._lcd_write_nibble(addr, (byte << 4) & 0xF0, mode)
        # 100ms delay after each full byte to prevent flooding
        time.sleep(0.1)

    # --- Communication Logic ---

    def perform_scan(self):
        self.found_devices = []
        self.device_listbox.delete(0, tk.END)
        self.append_log("Scanning I2C Bus for devices...", "#00BCD4")
        self.send_command("I2C:SCAN")

    def sanitize_hex(self, val, add_prefix=False):
        """Removes H, and spaces, optionally ensures 0x prefix for firmware"""
        if not val: return ""
        # Remove H and whitespace
        clean = re.sub(r'H|\s+', '', str(val).strip(), flags=re.IGNORECASE)
        # Ensure only hex chars remain
        clean = re.sub(r'0x', '', clean, flags=re.IGNORECASE)
        
        # Re-insert single spaces if it's a multi-byte string
        if len(clean) > 2:
            parts = [clean[i:i+2].upper() for i in range(0, len(clean), 2)]
            if add_prefix:
                return " ".join([f"0x{p}" for p in parts])
            return " ".join(parts)
        
        if add_prefix:
            return f"0x{clean.upper()}"
        return clean.upper()

    def parse_response(self, line):
        self.append_log(f"RX: {line}", "#8BC34A")
        
        errors = {
            "ERR 01": "NACK_ADDR (Device not found)",
            "ERR 02": "NACK_DATA (Command rejected)",
            "ERR 08": "W_NO_DATA (Write failed - syntax?)"
        }

        for code, desc in errors.items():
            if code in line:
                self.append_log(f"⚠ {desc}", "#EF5350")

        # OK STAT QEMPTY=1 QFULL=0 ERRCOUNT=00
        if "STAT" in line and "OK" in line:
            status_text = ""
            if "QEMPTY=1" in line: status_text += "✓ Buffer Empty  "
            if "ERRCOUNT=00" in line: 
                status_text += "✓ No Errors"
            else:
                err_match = re.search(r'ERRCOUNT=(\d+)', line)
                if err_match:
                    status_text += f"⚠ Total Errors: {err_match.group(1)}"
            
            self.engine_status.set(status_text or "System Ready")
        
        # OK SCAN 27 68
        elif "SCAN" in line and "OK" in line:
            # Extract hex addresses (2 chars) from line
            raw_data = line.replace("OK SCAN", "").strip()
            addresses = re.findall(r'([0-9A-Fa-f]{2})', raw_data)
            for addr in addresses:
                full_addr = f"0x{addr.upper()}"
                if full_addr not in self.found_devices:
                    self.found_devices.append(full_addr)
            self.update_device_list()
        
        # OK R 60
        elif "OK R" in line:
            parts = line.split()
            if len(parts) > 2:
                data_hex = " ".join(parts[2:])
                self.append_log(f"READ RESULT: {data_hex}", "#FFD54F")

    # --- Commands ---

    def identify_device(self):
        addr = self.selected_device.get()
        if not addr: 
            messagebox.showinfo("Identify", "Select a device from the list first.")
            return
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        self.append_log(f"Probing device at address {clean_addr}...", "#00BCD4")
        self.send_command(f"I2C:R {clean_addr} 1")

    def test_backlight(self):
        addr = self.selected_device.get() or "0x27"
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        self.append_log("Starting Flicker Test (Verify Speed)...", "#EF5350")
        def flash():
            for i in range(5):
                self.send_command(f"I2C:W {clean_addr} 0x08") # ON
                time.sleep(0.2)
                self.send_command(f"I2C:W {clean_addr} 0x00") # OFF
                time.sleep(0.2)
            self.send_command(f"I2C:W {clean_addr} 0x08") # Restore ON
            self.append_log("Flicker Test Done. If you didn't see 5 blinks, timing is too fast.", "#FFD54F")
        threading.Thread(target=flash, daemon=True).start()

    def lcd_init(self):
        addr = self.selected_device.get() or "0x27"
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        self.append_log(f"Deep Power-On Sync at {clean_addr}...", "#00BCD4")
        
        def run_sequence():
            time.sleep(1.0)
            self.bl_state = True
            
            # HD44780 "Wake Up" Handshake
            # 1. Start in 8-bit mode 3 times to sync controller
            for _ in range(3):
                self._lcd_write_nibble(clean_addr, 0x30, 0)
                time.sleep(0.2)
            
            # 2. Transition to 4-bit mode (0x20)
            self._lcd_write_nibble(clean_addr, 0x20, 0)
            time.sleep(0.2)

            # 3. Apply Multi-Step Config
            cfg = [
                (0x28, 0), # 4-bit, 2-line, 5x8
                (0x0C, 0), # Display ON
                (0x06, 0), # Entry Mode: Increment
                (0x01, 0), # Clear Display
                (0x80, 0)  # DDRAM Home
            ]
            for val, mode in cfg:
                self._lcd_send_byte(clean_addr, val, mode)
                time.sleep(0.2)
            
            self.append_log("Deep Sync Finished. Hardware should respond.", "#8BC34A")
            self.lcd_initialized = True  # Mark LCD as initialized

        threading.Thread(target=run_sequence, daemon=True).start()

    def lcd_test_blocks(self):
        """Diagnostic: Print all pixels to verify contrast"""
        addr = self.selected_device.get() or "0x27"
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        self.append_log("Test: Printing solid blocks...", "#FF9800")
        def run():
            self._lcd_send_byte(clean_addr, 0x01, 0) # Clear
            time.sleep(0.2)
            for _ in range(16):
                self._lcd_send_byte(clean_addr, 0xFF, 1) # Solid block
            self.append_log("Blocks sent. If it's still blank, adjust the contrast knob!", "#8BC34A")
        threading.Thread(target=run, daemon=True).start()

    def lcd_toggle_bl(self):
        self.bl_state = not self.bl_state
        self.bl_btn.config(text=f"Backlight: {'ON' if self.bl_state else 'OFF'}")
        addr = self.selected_device.get() or "0x27"
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        # Just send a dummy nibble with toggled BL bit
        self._lcd_write_nibble(clean_addr, 0x00, 0)

    def lcd_print(self):
        addr = self.selected_device.get() or "0x27"
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        text = self.lcd_text_entry.get()
        
        if not text:
            self.append_log("No text to print. Please enter text in the Write Text field.", "#EF5350")
            return
        
        # Update display preview (split into two lines if text is long)
        text_lines = text[:32]  # Max 32 characters for 2 lines of 16
        l1 = text_lines[:16] if len(text_lines) > 16 else text_lines
        l2 = text_lines[16:32] if len(text_lines) > 16 else ""
        
        self.lcd_disp1.config(text=l1)
        self.lcd_disp2.config(text=l2)
        
        self.append_log(f"Transmitting text to PCF8574T at {clean_addr}...", "#00BCD4")
        
        def send_text():
            # Ensure LCD is initialized and ready
            self.append_log("Preparing LCD for text display...", "#00BCD4")
            
            # Ensure backlight is on
            self.bl_state = True
            
            # Only do full initialization if not already initialized
            if not self.lcd_initialized:
                # Quick sync: Send function set to ensure 4-bit mode
                self._lcd_write_nibble(clean_addr, 0x20, 0)  # Function set: 4-bit mode
                time.sleep(0.1)
                
                # Configure LCD: 4-bit, 2-line, 5x8 font
                self._lcd_send_byte(clean_addr, 0x28, 0)  # Function set
                time.sleep(0.1)
                
                # Turn on display, cursor off, blink off
                self._lcd_send_byte(clean_addr, 0x0C, 0)  # Display control
                time.sleep(0.1)
                
                # Set entry mode: increment, no shift
                self._lcd_send_byte(clean_addr, 0x06, 0)  # Entry mode set
                time.sleep(0.1)
                self.lcd_initialized = True
            
            # Clear display (always clear before new text)
            self._lcd_send_byte(clean_addr, 0x01, 0)  # Clear display
            time.sleep(0.6)  # Clear command needs significant time - increased to 600ms for reliability
            
            # Set cursor to Line 1 (0x80)
            self._lcd_send_byte(clean_addr, 0x80, 0) 
            time.sleep(0.15)  # Wait for cursor position to be set
            
            # Send text for line 1
            self.append_log(f"Sending line 1: {l1}", "#90A4AE")
            for c in l1:
                self._lcd_send_byte(clean_addr, ord(c), 1)
                # (Note: self._lcd_send_byte already includes a 100ms safety sleep)
            
            # Set cursor to Line 2 (0xC0) if there's text for line 2
            if l2:
                self._lcd_send_byte(clean_addr, 0xC0, 0) 
                time.sleep(0.15)  # Wait for cursor position to be set
                self.append_log(f"Sending line 2: {l2}", "#90A4AE")
                for c in l2:
                    self._lcd_send_byte(clean_addr, ord(c), 1)
            
            self.append_log(f"Text sent to PCF8574T successfully. Check LCD display.", "#8BC34A")

        threading.Thread(target=send_text, daemon=True).start()

    def lcd_clear(self):
        addr = self.selected_device.get() or "0x27"
        clean_addr = self.sanitize_hex(addr, add_prefix=True)
        self._lcd_send_byte(clean_addr, 0x01, 0)
        time.sleep(0.2)
        self.lcd_disp1.config(text="")
        self.lcd_disp2.config(text="")
        self.append_log("LCD Screen Cleared.", "#8BC34A")

    def start_reading(self):
        if not self.reading and self.serial_conn and self.serial_conn.is_open:
            self.reading = True
            self.read_thread = threading.Thread(target=self.read_serial, daemon=True)
            self.read_thread.start()

    def stop_reading(self):
        self.reading = False
        if self.read_thread:
            self.read_thread.join(timeout=1)

    def send_command(self, cmd):
        if self.serial_conn and self.serial_conn.is_open:
            try:
                full_cmd = cmd + "\r\n"
                self.serial_conn.write(full_cmd.encode('ascii', errors='replace'))
                self.append_log(f"TX: {cmd}", "#90A4AE")
            except Exception as e:
                self.append_log(f"TX Error: {str(e)}", "#EF5350")
        else:
            self.append_log("Error: Serial not connected", "#EF5350")

    def read_serial(self):
        buffer = ""
        while self.reading:
            try:
                if self.serial_conn and self.serial_conn.in_waiting > 0:
                    data = self.serial_conn.read(self.serial_conn.in_waiting)
                    text = data.decode('ascii', errors='replace')
                    buffer += text
                    
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        line = line.strip()
                        if line:
                            self.parse_response(line)
                time.sleep(0.01)
            except Exception:
                time.sleep(0.1)

    def update_device_list(self):
        self.device_listbox.delete(0, tk.END)
        for dev in sorted(self.found_devices):
            self.device_listbox.insert(tk.END, dev)
        
        if self.found_devices:
            self.append_log(f"Scan complete. {len(self.found_devices)} devices found.", "#8BC34A")
            # Auto-select the first device if nothing is selected
            if not self.selected_device.get():
                self.device_listbox.select_set(0)
                self.selected_device.set(self.found_devices[0])

    def on_device_select(self, event):
        selection = self.device_listbox.curselection()
        if selection:
            addr = self.device_listbox.get(selection[0])
            self.selected_device.set(addr)

    def append_log(self, text, color):
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] ", "gray")
        self.log_text.insert(tk.END, f"{text}\n", color)
        self.log_text.see(tk.END)
        
        # Tag configuration
        self.log_text.tag_config("gray", foreground="#546E7A")
        self.log_text.tag_config("#8BC34A", foreground="#8BC34A")
        self.log_text.tag_config("#90A4AE", foreground="#90A4AE")
        self.log_text.tag_config("#EF5350", foreground="#EF5350")
        self.log_text.tag_config("#FFD54F", foreground="#FFD54F")
        self.log_text.tag_config("#00BCD4", foreground="#00BCD4")

    def do_wr(self):
        addr = self.selected_device.get()
        reg = self.reg_entry.get()
        if not addr or not reg: return
        self.send_command(f"I2C:WR {self.sanitize_hex(addr, True)} {self.sanitize_hex(reg, True)}")

    def do_r(self):
        addr = self.selected_device.get()
        count = self.data_entry.get() or "1"
        if not addr: return
        self.send_command(f"I2C:R {self.sanitize_hex(addr, True)} {count}")

    def do_w(self):
        addr = self.selected_device.get()
        bytes_data = self.data_entry.get()
        if not addr or not bytes_data: return
        self.send_command(f"I2C:W {self.sanitize_hex(addr, True)} {self.sanitize_hex(bytes_data, True)}")

    def destroy(self):
        self.stop_reading()
        super().destroy()

# Testing stub
if __name__ == "__main__":
    root = tk.Tk()
    root.title("I2C Protocol Manager Standalone")
    root.geometry("900x700")
    root.configure(bg="#1e1e1e")
    mgr = I2CProtocolManager(root)
    mgr.pack(fill="both", expand=True)
    root.mainloop()
