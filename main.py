import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import serial
import serial.tools.list_ports
import time
import random
from digital_io_frame import *
from max30102_sensor import *
from voltage_measurement import *
from resistance_measurement import *
from capacitance_measurement import *
from pwm_generator import *
# from sine_wave import *
from oscilloscope import *
from digital_io_frame import *
from sd_card_rw import *
from gpio import GPIO
from PIL import Image, ImageTk
from powersource import *
from logicanalyzer import *
from multimeter import MultimeterFrame
# import cv2 # Removed as it caused issues and is no longer used
from PIL import Image, ImageTk
import tkinter as tk
from pt100 import *
import os
import sys
from datetime import datetime
import threading
import subprocess
import shutil
import tempfile

class UARTTerminalFrame(tk.Frame):
    """UART Terminal with Code Editor and MPLAB Compilation"""
    def __init__(self, parent, serial_conn=None, protocol_name="UART"):
        super().__init__(parent)
        self.serial_conn = serial_conn
        self.protocol_name = protocol_name
        self.configure(bg="#1e1e1e")
        self.reading = False
        self.read_thread = None
        self.temp_dir = None
        self.current_file = None
        
        self.setup_ui()
        if self.serial_conn and self.serial_conn.is_open:
            self.start_reading()
        
    def setup_ui(self):
        # Main container
        main_container = tk.Frame(self, bg="#1e1e1e")
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        # Title
        title_label = tk.Label(main_container, 
                              text=f"{self.protocol_name} Terminal - Code Editor & Compiler", 
                              font=("Segoe UI", 16, "bold"),
                              fg="white", 
                              bg="#1e1e1e")
        title_label.pack(pady=(0, 20))
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill="both", expand=True)
        
        # Tab 1: Code Editor
        code_frame = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(code_frame, text="📝 Code Editor")
        self.setup_code_editor(code_frame)
        
        # Tab 2: Terminal Output
        terminal_frame = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(terminal_frame, text="💻 Terminal Output")
        self.setup_terminal_output(terminal_frame)
        
    def setup_code_editor(self, parent):
        """Setup code editor tab"""
        # Top toolbar
        toolbar = tk.Frame(parent, bg="#2d2d2d", height=50)
        toolbar.pack(fill="x", pady=(0, 10))
        
        # Compiler selection
        compiler_label = tk.Label(toolbar, text="Compiler:", font=("Segoe UI", 9), 
                                 bg="#2d2d2d", fg="white")
        compiler_label.pack(side="left", padx=(10, 5))
        
        self.compiler_var = tk.StringVar(value="xc8")
        compiler_combo = ttk.Combobox(toolbar, textvariable=self.compiler_var,
                                      values=["xc8", "xc16", "xc32"], 
                                      state="readonly", width=10)
        compiler_combo.pack(side="left", padx=(0, 10))
        
        # Device selection
        device_label = tk.Label(toolbar, text="Device:", font=("Segoe UI", 9),
                               bg="#2d2d2d", fg="white")
        device_label.pack(side="left", padx=(10, 5))
        
        self.device_var = tk.StringVar(value="PIC18F45K22")
        device_entry = tk.Entry(toolbar, textvariable=self.device_var, 
                               font=("Segoe UI", 9), width=20, bg="#1a1a1a", 
                               fg="white", insertbackground="white")
        device_entry.pack(side="left", padx=(0, 10))
        
        # Compile button
        compile_btn = tk.Button(toolbar,
                               text="🔨 Compile",
                               font=("Segoe UI", 10, "bold"),
                               bg="#28a745",
                               fg="white",
                               relief="flat",
                               padx=20,
                               pady=5,
                               command=self.compile_code)
        compile_btn.pack(side="left", padx=(10, 5))
        
        # Load file button
        load_btn = tk.Button(toolbar,
                            text="📂 Load File",
                            font=("Segoe UI", 10),
                            bg="#0d6efd",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.load_code_file)
        load_btn.pack(side="left", padx=(5, 5))
        
        # Save file button
        save_btn = tk.Button(toolbar,
                            text="💾 Save",
                            font=("Segoe UI", 10),
                            bg="#6c757d",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.save_code_file)
        save_btn.pack(side="left", padx=(5, 10))
        
        # Code editor area
        editor_frame = tk.Frame(parent, bg="#2d2d2d", relief="solid", bd=1)
        editor_frame.pack(fill="both", expand=True)
        
        self.code_text = scrolledtext.ScrolledText(
            editor_frame,
            font=("Consolas", 11),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="#d4d4d4",
            selectbackground="#264f78",
            wrap="none",
            tabs=4
        )
        self.code_text.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Add placeholder code
        placeholder_code = """#include <xc.h>

// Configuration bits
#pragma config FOSC = INTOSC
#pragma config WDTE = OFF
#pragma config PWRTE = ON
#pragma config MCLRE = ON
#pragma config CP = OFF
#pragma config CPD = OFF
#pragma config BOREN = ON
#pragma config CLKOUTEN = OFF
#pragma config IESO = ON
#pragma config FCMEN = ON

// Main function
void main(void) {
    // Initialize oscillator
    OSCCON = 0x70;  // 8MHz internal oscillator
    
    // Configure PORTB as output
    TRISB = 0x00;
    PORTB = 0x00;
    
    // Main loop
    while(1) {
        PORTB = 0xFF;  // Turn on all LEDs
        __delay_ms(500);
        PORTB = 0x00;  // Turn off all LEDs
        __delay_ms(500);
    }
    
    return;
}"""
        self.code_text.insert("1.0", placeholder_code)
        
    def setup_terminal_output(self, parent):
        """Setup terminal output tab"""
        # Terminal output area
        terminal_frame = tk.Frame(parent, bg="#2d2d2d", relief="solid", bd=1)
        terminal_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        self.terminal_text = scrolledtext.ScrolledText(
            terminal_frame,
            font=("Consolas", 10),
            bg="#0c0c0c",
            fg="#00ff00",
            insertbackground="#00ff00",
            selectbackground="#333333",
            wrap="word",
            state="disabled"
        )
        self.terminal_text.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Configure text tags for colored output
        self.terminal_text.tag_config("error", foreground="#ff4444", font=("Consolas", 10, "bold"))
        self.terminal_text.tag_config("success", foreground="#44ff44")
        self.terminal_text.tag_config("warning", foreground="#ffaa00")
        self.terminal_text.tag_config("info", foreground="#00ff00")
        
        # Terminal controls
        controls_frame = tk.Frame(parent, bg="#1e1e1e")
        controls_frame.pack(fill="x", pady=5)
        
        # Input Field for Interactive Mode
        input_frame = tk.Frame(controls_frame, bg="#1e1e1e")
        input_frame.pack(fill="x", side="top", pady=(0, 5))
        
        tk.Label(input_frame, text="Command:", fg="white", bg="#1e1e1e").pack(side="left", padx=(0, 5))
        
        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(input_frame, textvariable=self.input_var, font=("Consolas", 10))
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.input_entry.bind("<Return>", lambda e: self.send_input())
        
        send_btn = tk.Button(input_frame, text="Send", command=self.send_input,
                            bg="#28a745", fg="white", font=("Segoe UI", 9, "bold"))
        send_btn.pack(side="left")

        # Bottom row controls
        bottom_controls = tk.Frame(controls_frame, bg="#1e1e1e")
        bottom_controls.pack(fill="x", side="top")

        clear_terminal_btn = tk.Button(bottom_controls,
                                      text="Clear Terminal",
                                      font=("Segoe UI", 10),
                                      bg="#dc3545",
                                      fg="white",
                                      relief="flat",
                                      padx=15,
                                      pady=5,
                                      command=self.clear_terminal)
        clear_terminal_btn.pack(side="left", padx=(0, 10))
        
        # Auto-scroll toggle
        self.auto_scroll = tk.BooleanVar(value=True)
        auto_scroll_check = tk.Checkbutton(bottom_controls,
                                           text="Auto-scroll",
                                           variable=self.auto_scroll,
                                           font=("Segoe UI", 9),
                                           fg="white",
                                           bg="#1e1e1e",
                                           selectcolor="#2d2d2d",
                                           activebackground="#1e1e1e",
                                           activeforeground="white")
        auto_scroll_check.pack(side="left")
        
        # CR/LF toggle for input
        self.add_newline = tk.BooleanVar(value=True)
        newline_check = tk.Checkbutton(bottom_controls,
                                           text="Append \\n",
                                           variable=self.add_newline,
                                           font=("Segoe UI", 9),
                                           fg="white",
                                           bg="#1e1e1e",
                                           selectcolor="#2d2d2d",
                                           activebackground="#1e1e1e",
                                           activeforeground="white")
        newline_check.pack(side="left", padx=10)

        # Status label
        self.status_label = tk.Label(bottom_controls,
                                    text="Ready",
                                    font=("Segoe UI", 9),
                                    fg="#6c757d",
                                    bg="#1e1e1e")
        self.status_label.pack(side="right", padx=10)

    def send_input(self):
        """Send input from entry to serial"""
        cmd = self.input_var.get().strip()
        if not cmd:
            return
            
        # Check for local commands
        cmd_parts = cmd.split(maxsplit=1)
        base_cmd = cmd_parts[0].lower()
        
        if base_cmd in ["ls", "dir"]:
            try:
                cwd = os.path.dirname(os.path.abspath(__file__))
                files = sorted([f for f in os.listdir(cwd) if not f.startswith('.')])
                valid_exts = {'.py', '.c', '.h', '.txt', '.md', '.json'}
                files = [f for f in files if os.path.splitext(f)[1].lower() in valid_exts]
                
                self.append_terminal(f"📂 Files in {os.path.basename(cwd)}:\n", "info")
                # Group in columns of 3
                for i in range(0, len(files), 3):
                    chunk = files[i:i+3]
                    self.append_terminal(f"  {'  '.join(f'{f:<25}' for f in chunk)}\n", "info")
                self.input_var.set("")
                return
            except Exception as e:
                self.append_terminal(f"❌ Error listing files: {str(e)}\n", "error")
                return

        if base_cmd in ["clear", "cls"]:
            self.clear_terminal()
            self.input_var.set("")
            return

        if base_cmd in ["vi", "vim", "edit", "code"] and len(cmd_parts) > 1:
            filename = cmd_parts[1].strip()
            # Try to find file
            if os.path.exists(filename):
                filepath = os.path.abspath(filename)
            else:
                # Try relative to current script
                filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
                
            if os.path.exists(filepath):
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    self.code_text.delete("1.0", tk.END)
                    self.code_text.insert("1.0", content)
                    self.current_file = filepath
                    self.append_terminal(f"✅ Opened local file: {filename}\n", "success")
                    self.notebook.select(0) # Switch to editor tab
                    self.input_var.set("")
                    return
                except Exception as e:
                    self.append_terminal(f"❌ Error opening file: {str(e)}\n", "error")
                    return
            else:
                self.append_terminal(f"❌ File not found: {filename}\n", "error")
                return

        if self.serial_conn and self.serial_conn.is_open:
            try:
                msg = cmd
                if self.add_newline.get():
                    msg += "\n"
                self.serial_conn.write(msg.encode('utf-8'))
                self.append_terminal(f"> {cmd}\n", "info") # Echo locally
                self.input_var.set("") # Clear input
            except Exception as e:
                self.append_terminal(f"Error sending: {e}\n", "error")
        else:
            self.append_terminal("Error: Not connected\n", "error")
        
    def find_compiler_path(self, compiler_type):
        """Find MPLAB compiler executable path"""
        # Map generic type to likely executable names
        exe_map = {
            "xc8": ["xc8.exe", "xc8-cc.exe"],
            "xc16": ["xc16-gcc.exe"],
            "xc32": ["xc32-gcc.exe"]
        }
        
        possibles = exe_map.get(compiler_type, [f"{compiler_type}.exe"])
        
        # Check specific paths first
        for exe in possibles:
            # Check PATH
            path = shutil.which(exe)
            if path:
                return path
                
            # Check common locations
            common_paths = [
                f"C:\\Program Files\\Microchip\\{compiler_type}\\v*\\bin\\{exe}",
                f"C:\\Program Files (x86)\\Microchip\\{compiler_type}\\v*\\bin\\{exe}",
                f"C:\\Program Files\\Microchip\\MPLABX\\v*\\mpasmx\\{compiler_type}\\bin\\{exe}",
            ]
            
            # Using glob for version wildcards would be better but simple check for now
            # Let's try to find a real path
            import glob
            for pattern in common_paths:
                matches = glob.glob(pattern)
                if matches:
                    return matches[-1] # Return latest version found
        
        return None
    
    def compile_code(self):
        """Compile code using MPLAB compiler"""
        code = self.code_text.get("1.0", tk.END).strip()
        
        if not code:
            self.append_terminal("❌ Error: No code to compile!\n", "error")
            return
        
        compiler_name = self.compiler_var.get()
        device = self.device_var.get().strip()
        
        if not device:
            self.append_terminal("❌ Error: Please specify a device!\n", "error")
            return
        
        # Find compiler
        compiler_path = self.find_compiler_path(compiler_name)
        if not compiler_path:
            error_msg = f"❌ Error: {compiler_name} compiler executable not found!\n"
            error_msg += "Please install MPLAB XC Compiler or add it to PATH.\n"
            self.append_terminal(error_msg, "error")
            return
        
        self.append_terminal(f"\n{'='*60}\n", "info")
        self.append_terminal(f"🔨 Compiling with {compiler_name}...\n", "info")
        self.append_terminal(f"Device: {device}\n", "info")
        self.append_terminal(f"Compiler: {compiler_path}\n", "info")
        self.append_terminal(f"{'='*60}\n\n", "info")
        
        # Switch to terminal tab
        self.notebook.select(1)
        
        # Create temporary directory and file
        try:
            if not self.temp_dir:
                self.temp_dir = tempfile.mkdtemp(prefix="easydaq_compile_")
            
            # Determine file extension based on compiler
            ext_map = {"xc8": ".c", "xc16": ".c", "xc32": ".c"}
            file_ext = ext_map.get(compiler_name, ".c")
            self.current_file = os.path.join(self.temp_dir, f"main{file_ext}")
            
            # Write code to file
            with open(self.current_file, 'w', encoding='utf-8') as f:
                f.write(code)
            
            self.append_terminal(f"📝 Source file: {self.current_file}\n", "info")
            
            # Build compile command based on compiler type
            output_file = os.path.join(self.temp_dir, "main")
            compile_cmd = []
            hex_cmd = []
            
            if compiler_name == "xc8":
                # XC8 compiler syntax (generates HEX directly usually)
                compile_cmd = [
                    compiler_path,
                    f"--chip={device}",
                    "--opt=+speed",
                    "--warn=0",
                    "--asmlist",
                    "-C", 
                    self.current_file,
                    f"-O{output_file}"
                ]
            elif compiler_name == "xc16":
                # XC16 compiler syntax
                # 1. Compile and Link to ELF
                compile_cmd = [
                    compiler_path,
                    f"-mcpu={device}",
                    "-O1",
                    "-omf=elf", # Ensure ELF output
                    "-g",
                    "-Wall",
                    "-Wextra",
                    self.current_file, # No -c, we want linking
                    f"-o{output_file}.elf"
                ]
                
                # 2. Convert ELF to HEX using bin2hex
                bin_dir = os.path.dirname(compiler_path)
                bin2hex_path = os.path.join(bin_dir, "xc16-bin2hex.exe")
                if not os.path.exists(bin2hex_path):
                     # Try generic name if specific not found
                    bin2hex_path = shutil.which("xc16-bin2hex")
                    
                if bin2hex_path:
                    hex_cmd = [
                        bin2hex_path,
                        f"{output_file}.elf"
                    ]
                else:
                    self.append_terminal("⚠️ Warning: xc16-bin2hex not found, cannot generate HEX file.\n", "warning")

            elif compiler_name == "xc32":
                # XC32 compiler syntax
                compile_cmd = [
                    compiler_path,
                    f"-mprocessor={device}",
                    "-O1",
                    "-g",
                    "-Wall",
                    "-Wextra",
                    self.current_file,
                    f"-o{output_file}.elf"
                ]
                
                bin_dir = os.path.dirname(compiler_path)
                bin2hex_path = os.path.join(bin_dir, "xc32-bin2hex.exe")
                if not os.path.exists(bin2hex_path):
                    bin2hex_path = shutil.which("xc32-bin2hex")
                    
                if bin2hex_path:
                    hex_cmd = [
                        bin2hex_path,
                        f"{output_file}.elf"
                    ]

            else:
                # Generic fallback
                compile_cmd = [
                    compiler_path,
                    f"--chip={device}",
                    self.current_file,
                    f"-o{output_file}"
                ]
            
            self.append_terminal(f"🔧 Build Command: {' '.join(compile_cmd)}\n", "info")
            if hex_cmd:
                self.append_terminal(f"🔧 Hex Command: {' '.join(hex_cmd)}\n", "info")
            self.append_terminal("\n", "info")
            
            # Run compilation in background thread
            threading.Thread(target=self.run_compilation, 
                           args=(compile_cmd, self.temp_dir, hex_cmd), 
                           daemon=True).start()
            
        except Exception as e:
            self.append_terminal(f"❌ Error preparing compilation: {str(e)}\n", "error")
    
    def run_compilation(self, cmd, work_dir, hex_cmd=None):
        """Run compilation process"""
        try:
            self.status_label.config(text="Compiling...", fg="#ffa500")
            
            # Run compiler
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=work_dir,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Read output line by line and detect errors
            error_count = 0
            warning_count = 0
            
            for line in process.stdout:
                self.append_terminal(line, "compiler")
                # Count errors and warnings
                line_lower = line.lower()
                if any(keyword in line_lower for keyword in ["error", "fatal", "failed"]):
                    error_count += 1
                elif "warning" in line_lower:
                    warning_count += 1
            
            # Wait for completion
            return_code = process.wait()
            
            # Summary
            if return_code == 0 and error_count == 0:
                self.append_terminal("✅ Compilation successful!\n", "success")
                
                # Run HEX generation if command provided
                if hex_cmd:
                    self.status_label.config(text="Generating HEX...", fg="#ffa500")
                    self.append_terminal("🔨 Generating HEX file...\n", "info")
                    
                    hex_process = subprocess.Popen(
                        hex_cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        cwd=work_dir,
                        text=True
                    )
                    
                    for line in hex_process.stdout:
                         self.append_terminal(line, "compiler")
                    
                    hex_return_code = hex_process.wait()
                    
                    if hex_return_code == 0:
                        self.append_terminal("✅ HEX file generation successful!\n", "success")
                    else:
                        self.append_terminal("❌ HEX file generation failed!\n", "error")
                        return_code = hex_return_code # Mark overall failure
                
                if warning_count > 0:
                    self.append_terminal(f"⚠️  {warning_count} warning(s) generated\n", "warning")
                
                if return_code == 0:
                    self.status_label.config(text="Build successful", fg="#28a745")
                else:
                    self.status_label.config(text="Build failed", fg="#dc3545")
                
                # Check for output files
                hex_file = os.path.join(work_dir, "main.hex")
                if os.path.exists(hex_file):
                    self.append_terminal(f"📦 HEX file generated: {hex_file}\n", "success")
                    
                    # Optional user notification of location (or copy it somewhere)
                    # For now just showing in terminal is enough per request
            else:
                self.append_terminal(f"❌ Build failed!\n", "error")
                if error_count > 0:
                    self.append_terminal(f"   Found {error_count} error(s)\n", "error")
                if warning_count > 0:
                    self.append_terminal(f"   Found {warning_count} warning(s)\n", "warning")
                self.status_label.config(text=f"Build failed ({error_count} errors)", fg="#dc3545")
            
            self.append_terminal(f"{'='*60}\n\n", "info")
                
        except FileNotFoundError:
            self.append_terminal(f"\n❌ Error: Compiler executable not found!\n", "error")
            self.status_label.config(text="Compiler not found", fg="#dc3545")
        except Exception as e:
            self.append_terminal(f"\n❌ Compilation error: {str(e)}\n", "error")
            self.status_label.config(text="Compilation error", fg="#dc3545")
    
    def append_terminal(self, text, msg_type="info"):
        """Append text to terminal output with color coding (thread-safe)"""
        # Ensure we're on the main thread for Tkinter operations
        def _append():
            try:
                self.terminal_text.config(state="normal")
                
                # Color coding based on message type
                if msg_type == "error":
                    self.terminal_text.insert(tk.END, text, "error")
                    self.terminal_text.tag_config("error", foreground="#ff4444", font=("Consolas", 10, "bold"))
                elif msg_type == "success":
                    self.terminal_text.insert(tk.END, text, "success")
                    self.terminal_text.tag_config("success", foreground="#44ff44")
                elif msg_type == "warning":
                    self.terminal_text.insert(tk.END, text, "warning")
                    self.terminal_text.tag_config("warning", foreground="#ffaa00")
                elif msg_type == "compiler":
                    # Enhanced error detection in compiler output
                    text_lower = text.lower()
                    # Check for various error patterns
                    error_patterns = [
                        "error", "failed", "fatal", "cannot", "undefined", "missing",
                        "syntax error", "expected", "invalid", "unrecognized", 
                        "no such file", "cannot find", "undefined reference",
                        "conflicting", "redefinition", "expected declaration"
                    ]
                    warning_patterns = ["warning", "deprecated", "unused"]
                    
                    is_error = any(pattern in text_lower for pattern in error_patterns)
                    is_warning = any(pattern in text_lower for pattern in warning_patterns)
                    
                    if is_error:
                        self.terminal_text.insert(tk.END, text, "error")
                    elif is_warning:
                        self.terminal_text.insert(tk.END, text, "warning")
                    else:
                        self.terminal_text.insert(tk.END, text)
                else:
                    self.terminal_text.insert(tk.END, text)
                
                if self.auto_scroll.get():
                    self.terminal_text.see(tk.END)
                self.terminal_text.config(state="disabled")
            except Exception as e:
                # Fallback if there's an error
                try:
                    self.terminal_text.config(state="normal")
                    self.terminal_text.insert(tk.END, text)
                    self.terminal_text.config(state="disabled")
                except:
                    pass
        
        # Schedule on main thread if not already on it
        try:
            self.after(0, _append)
        except:
            # If after() fails, try direct call (we might already be on main thread)
            try:
                _append()
            except:
                pass
    
    def clear_terminal(self):
        """Clear terminal output"""
        self.terminal_text.config(state="normal")
        self.terminal_text.delete("1.0", tk.END)
        self.terminal_text.config(state="disabled")
    
    def load_code_file(self):
        """Load code from file"""
        file_path = filedialog.askopenfilename(
            title="Load Code File",
            filetypes=[
                ("C files", "*.c"),
                ("Header files", "*.h"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    self.code_text.delete("1.0", tk.END)
                    self.code_text.insert("1.0", content)
                    self.append_terminal(f"✅ Loaded: {os.path.basename(file_path)}\n", "success")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file:\n{str(e)}")
    
    def save_code_file(self):
        """Save code to file"""
        file_path = filedialog.asksaveasfilename(
            title="Save Code File",
            defaultextension=".c",
            filetypes=[
                ("C files", "*.c"),
                ("Header files", "*.h"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                code = self.code_text.get("1.0", tk.END)
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(code)
                self.append_terminal(f"✅ Saved: {os.path.basename(file_path)}\n", "success")
                messagebox.showinfo("Success", f"Code saved to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")
    
    def start_reading(self):
        """Start reading from serial port"""
        if not self.reading and self.serial_conn and self.serial_conn.is_open:
            self.reading = True
            self.read_thread = threading.Thread(target=self.read_serial, daemon=True)
            self.read_thread.start()
    
    def stop_reading(self):
        """Stop reading from serial port"""
        self.reading = False
        if self.read_thread:
            self.read_thread.join(timeout=1)
    
    def read_serial(self):
        """Read data from serial port in background thread"""
        while self.reading:
            try:
                if self.serial_conn and self.serial_conn.is_open:
                    if self.serial_conn.in_waiting > 0:
                        data = self.serial_conn.read(self.serial_conn.in_waiting)
                        try:
                            text = data.decode('utf-8', errors='replace')
                            self.append_terminal(f"[{self.protocol_name}] {text}", "info")
                        except Exception as e:
                            hex_str = ' '.join(f'{b:02X}' for b in data)
                            self.append_terminal(f"[{self.protocol_name} HEX] {hex_str}\n", "info")
                time.sleep(0.01)
            except Exception as e:
                self.append_terminal(f"\n[{self.protocol_name} ERROR] {str(e)}\n", "error")
                time.sleep(0.1)
    
    def destroy(self):
        """Clean up when frame is destroyed"""
        self.stop_reading()
        # Clean up temporary directory
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                import shutil
                shutil.rmtree(self.temp_dir)
            except:
                pass
        super().destroy()

class I2CTerminalFrame(UARTTerminalFrame):
    """I2C Terminal with I2C Command Sender"""
    def __init__(self, parent, serial_conn=None):
        # Initialize language variable BEFORE calling super().__init__ 
        # because setup_ui() will call setup_code_editor() which needs this
        self.language_var = tk.StringVar(value="I2C Commands")
        # Queue for Python input from command bar
        from queue import Queue
        self.python_input_queue = Queue()
        self.waiting_for_python_input = False
        
        # For C program interactive execution
        self.c_process = None
        self.c_process_thread = None
        self.waiting_for_c_input = False
        
        # For JavaScript program interactive execution
        self.js_process = None
        self.js_process_thread = None
        self.waiting_for_js_input = False
        
        super().__init__(parent, serial_conn, protocol_name="I2C")

    def setup_code_editor(self, parent):
        """Setup custom I2C command editor (No MPLAB)"""
        # Top toolbar
        toolbar = tk.Frame(parent, bg="#2d2d2d", height=50)
        toolbar.pack(fill="x", pady=(0, 10))
        
        # Title/Instruction
        label = tk.Label(toolbar, text="I2C Command Sequencer", font=("Segoe UI", 10, "bold"), 
                         bg="#2d2d2d", fg="white")
        label.pack(side="left", padx=(10, 10))
        
        # Language/Compiler selection dropdown
        language_label = tk.Label(toolbar, text="Language:", font=("Segoe UI", 9), 
                                 bg="#2d2d2d", fg="white")
        language_label.pack(side="left", padx=(10, 5))
        
        # Use existing language_var (initialized in __init__)
        language_combo = ttk.Combobox(toolbar, textvariable=self.language_var,
                                      values=["I2C Commands", "Python", "C", "JavaScript"], 
                                      state="readonly", width=15)
        language_combo.pack(side="left", padx=(0, 10))
        language_combo.bind("<<ComboboxSelected>>", self.on_language_change)
        
        # Run button
        run_btn = tk.Button(toolbar,
                           text="▶ Run Sequence",
                           font=("Segoe UI", 10, "bold"),
                           bg="#28a745",
                           fg="white",
                           relief="flat",
                           padx=20,
                           pady=5,
                           command=self.run_i2c_commands)
        run_btn.pack(side="left", padx=(5, 5))
        
        # New file button
        new_btn = tk.Button(toolbar,
                            text="📄 New File",
                            font=("Segoe UI", 10),
                            bg="#17a2b8",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.new_code_file)
        new_btn.pack(side="left", padx=(5, 5))

        # Load file button
        load_btn = tk.Button(toolbar,
                            text="📂 Load File",
                            font=("Segoe UI", 10),
                            bg="#0d6efd",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.load_code_file)
        load_btn.pack(side="left", padx=(5, 5))
        
        # Save file button
        save_btn = tk.Button(toolbar,
                            text="💾 Save",
                            font=("Segoe UI", 10),
                            bg="#6c757d",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.save_code_file)
        save_btn.pack(side="left", padx=(5, 10))
        
        # Code editor area
        editor_frame = tk.Frame(parent, bg="#2d2d2d", relief="solid", bd=1)
        editor_frame.pack(fill="both", expand=True)
        
        self.code_text = scrolledtext.ScrolledText(
            editor_frame,
            font=("Consolas", 11),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="#d4d4d4",
            selectbackground="#264f78",
            wrap="none",
            tabs=4
        )
        self.code_text.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Custom default for I2C - MAX30102 Heart Rate Setup
        placeholder_code = """# MAX30102 Heart Rate Sensor Setup
AI2CON7B      # 1. Enable I2C Interface

PRINT Initializing Heart Rate Sensor...
# 1. Reset
W 57 09 40
WAIT 0.5

# 2. Interrupt Enable (A_FULL + PPG_RDY)
W 57 02 C0
W 57 03 00

# 3. FIFO Setup (Avg 4, Rollover En)
W 57 08 4F
W 57 04 00    # FIFO Wr Ptr
W 57 05 00    # Ovr Counter
W 57 06 00    # FIFO Rd Ptr

# 4. Mode Config (SpO2 Mode: Red + IR)
W 57 09 03

# 5. SpO2 Config (Range 4096, 100Hz)
W 57 0A 27

# 6. LED Pulse Amplitude (7mA approx)
W 57 0C 24    # LED1 (Red)
W 57 0D 24    # LED2 (IR)

PRINT Configuration Complete!
PRINT Verifying Mode (Expect 0x03)...
R 57 09

PRINT Reading Status (Expect new data)...
R 57 00

PRINT Sensor is now running and collecting data.
PRINT Use 'R 57 07' to read FIFO data.
"""
        self.code_text.insert("1.0", placeholder_code)

    def new_code_file(self):
        """Clear the editor for a new file"""
        if messagebox.askyesno("New File", "Are you sure? Unsaved changes will be lost."):
            self.code_text.delete("1.0", tk.END)
            self.append_terminal("📄 New file created.\n", "info")

    def load_code_file(self):
        """Load code from file (Overridden for I2C defaults)"""
        file_path = filedialog.askopenfilename(
            title="Load I2C Command File",
            filetypes=[
                ("Text files", "*.txt"),
                ("I2C files", "*.i2c"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    self.code_text.delete("1.0", tk.END)
                    self.code_text.insert("1.0", content)
                    self.append_terminal(f"✅ Loaded: {os.path.basename(file_path)}\n", "success")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file:\n{str(e)}")

    def save_code_file(self):
        """Save code to file (Overridden for I2C defaults)"""
        file_path = filedialog.asksaveasfilename(
            title="Save I2C Command File",
            defaultextension=".txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("I2C files", "*.i2c"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                code = self.code_text.get("1.0", tk.END)
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(code)
                self.append_terminal(f"✅ Saved: {os.path.basename(file_path)}\n", "success")
                messagebox.showinfo("Success", f"Commands saved to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")

    def setup_terminal_output(self, parent):
        """Override to add language dropdown in terminal section"""
        # Terminal output area
        terminal_frame = tk.Frame(parent, bg="#2d2d2d", relief="solid", bd=1)
        terminal_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        self.terminal_text = scrolledtext.ScrolledText(
            terminal_frame,
            font=("Consolas", 10),
            bg="#0c0c0c",
            fg="#00ff00",
            insertbackground="#00ff00",
            selectbackground="#333333",
            wrap="word",
            state="disabled"
        )
        self.terminal_text.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Configure text tags for colored output
        self.terminal_text.tag_config("error", foreground="#ff4444", font=("Consolas", 10, "bold"))
        self.terminal_text.tag_config("success", foreground="#44ff44")
        self.terminal_text.tag_config("warning", foreground="#ffaa00")
        self.terminal_text.tag_config("info", foreground="#00ff00")
        
        # Terminal controls
        controls_frame = tk.Frame(parent, bg="#1e1e1e")
        controls_frame.pack(fill="x", pady=5)
        
        # Input Field for Interactive Mode
        input_frame = tk.Frame(controls_frame, bg="#1e1e1e")
        input_frame.pack(fill="x", side="top", pady=(0, 5))
        
        # Language dropdown in terminal
        language_label = tk.Label(input_frame, text="Language:", font=("Segoe UI", 9), 
                                 bg="#1e1e1e", fg="white")
        language_label.pack(side="left", padx=(0, 5))
        
        # Use the same variable as in code editor
        terminal_language_combo = ttk.Combobox(input_frame, textvariable=self.language_var,
                                              values=["I2C Commands", "Python", "C", "JavaScript"], 
                                              state="readonly", width=15)
        terminal_language_combo.pack(side="left", padx=(0, 10))
        terminal_language_combo.bind("<<ComboboxSelected>>", self.on_language_change)
        
        tk.Label(input_frame, text="Command:", fg="white", bg="#1e1e1e").pack(side="left", padx=(0, 5))
        
        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(input_frame, textvariable=self.input_var, font=("Consolas", 10))
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.input_entry.bind("<Return>", lambda e: self.send_input())
        
        send_btn = tk.Button(input_frame, text="Send", command=self.send_input,
                            bg="#28a745", fg="white", font=("Segoe UI", 9, "bold"))
        send_btn.pack(side="left")

        # Bottom row controls
        bottom_controls = tk.Frame(controls_frame, bg="#1e1e1e")
        bottom_controls.pack(fill="x", side="top")

        clear_terminal_btn = tk.Button(bottom_controls,
                                      text="Clear Terminal",
                                      font=("Segoe UI", 10),
                                      bg="#dc3545",
                                      fg="white",
                                      relief="flat",
                                      padx=15,
                                      pady=5,
                                      command=self.clear_terminal)
        clear_terminal_btn.pack(side="left", padx=(0, 10))
        
        # Auto-scroll toggle (required by append_terminal method)
        self.auto_scroll = tk.BooleanVar(value=True)
        auto_scroll_check = tk.Checkbutton(bottom_controls,
                                           text="Auto-scroll",
                                           variable=self.auto_scroll,
                                           font=("Segoe UI", 9),
                                           fg="white",
                                           bg="#1e1e1e",
                                           selectcolor="#2d2d2d",
                                           activebackground="#1e1e1e",
                                           activeforeground="white")
        auto_scroll_check.pack(side="left", padx=(0, 10))
        
        # CR/LF toggle for input (from parent class)
        self.add_newline = tk.BooleanVar(value=True)
        newline_check = tk.Checkbutton(bottom_controls,
                                       text="Append \\n",
                                       variable=self.add_newline,
                                       font=("Segoe UI", 9),
                                       fg="white",
                                       bg="#1e1e1e",
                                       selectcolor="#2d2d2d",
                                       activebackground="#1e1e1e",
                                       activeforeground="white")
        newline_check.pack(side="left", padx=(0, 10))
        
        # Status label
        self.status_label = tk.Label(bottom_controls, text="Ready", 
                                     font=("Segoe UI", 9), 
                                     fg="#6c757d", bg="#1e1e1e")
        self.status_label.pack(side="left")
    
    def read_serial(self):
        """Custom I2C Serial Reader with Spam Filter"""
        buffer = ""
        while self.reading:
            try:
                if self.serial_conn and self.serial_conn.is_open:
                    if self.serial_conn.in_waiting > 0:
                        data = self.serial_conn.read(self.serial_conn.in_waiting)
                        try:
                            text = data.decode('utf-8', errors='replace')
                            buffer += text
                            
                            while '\n' in buffer:
                                line, buffer = buffer.split('\n', 1)
                                line = line.strip()
                                
                                # Priority: Always show data/results
                                keep_patterns = ["Read:", "Wrote:", "Device", "Register", "Verified", "Value"]
                                has_data = any(pat in line for pat in keep_patterns)

                                # Filter out repetitive menu text (only if no data)
                                spam_patterns = [
                                    "=== I2C Interactive Mode ===",
                                    "Usage:",
                                    "R <device> <register>",
                                    "W <device> <register> <data>",
                                    "Example: R 57 FF",
                                    "Enter I2C command"
                                ]
                                
                                is_spam = any(pat in line for pat in spam_patterns)
                                
                                if has_data or (not is_spam and line):
                                    # Clean up prompt if mixed with data
                                    if "Enter I2C command" in line and has_data:
                                        # Extract just the result part if possible
                                        parts = line.split(":", 1)
                                        if len(parts) > 1 and "Read" in parts[1]:
                                            line = parts[1].strip()
                                    
                                    self.append_terminal(f"[I2C] {line}\n", "info")
                                    
                        except Exception as e:
                            pass
                time.sleep(0.01)
            except Exception as e:
                time.sleep(0.1)

    def on_language_change(self, event=None):
        """Handle language selection change"""
        # Update placeholder or provide feedback
        language = self.language_var.get()
        if language == "C":
            self.append_terminal(f"📝 Language set to: {language}\n", "info")
        elif language == "Python":
            self.append_terminal(f"📝 Language set to: {language}\n", "info")
        elif language == "JavaScript":
            self.append_terminal(f"📝 Language set to: {language}\n", "info")
        else:
            self.append_terminal(f"📝 Language set to: {language}\n", "info")
    
    def is_python_code(self, code):
        """Detect if code is Python code"""
        python_keywords = [
            'print(', 'input(', 'def ', 'import ', 'from ', 'if __name__',
            'class ', 'for ', 'while ', 'if ', 'elif ', 'else:', 'try:',
            'except', 'finally', 'with ', 'as ', 'return ', 'yield ',
            'lambda ', 'and ', 'or ', 'not ', 'in ', 'is ', 'True', 'False',
            'None', 'len(', 'range(', 'str(', 'int(', 'float(', 'list(',
            'dict(', 'tuple(', 'set(', 'sorted(', 'enumerate('
        ]
        code_lower = code.lower()
        # Check if code contains Python keywords
        keyword_count = sum(1 for keyword in python_keywords if keyword in code_lower)
        # Also check for Python-style comments
        has_python_comment = '#' in code and not any(cmd.startswith(('W ', 'R ', 'AI2C', 'WAIT', 'PRINT')) for cmd in code.split('\n')[:5])
        # If it has multiple Python keywords or Python-style structure, it's likely Python
        return keyword_count >= 2 or (keyword_count >= 1 and has_python_comment)
    
    def is_c_code(self, code):
        """Detect if code is C code"""
        c_keywords = [
            '#include', '#define', '#ifdef', '#ifndef', '#endif',
            'int main(', 'void main(', 'char ', 'int ', 'float ', 'double ',
            'printf(', 'scanf(', 'malloc(', 'free(', 'sizeof(',
            'struct ', 'typedef ', 'enum ', 'union ', 'static ', 'const ',
            'return ', 'if (', 'else', 'for (', 'while (', 'do {',
            'switch (', 'case ', 'break;', 'continue;', 'goto '
        ]
        code_lower = code.lower()
        # Check if code contains C keywords
        keyword_count = sum(1 for keyword in c_keywords if keyword.lower() in code_lower)
        # Also check for C-style includes and main function
        has_include = '#include' in code
        has_main = 'main(' in code_lower or 'main (' in code_lower
        # If it has C keywords and structure, it's likely C
        return (keyword_count >= 2) or (has_include and has_main) or (keyword_count >= 1 and has_main)
    
    def is_javascript_code(self, code):
        """Detect if code is JavaScript code"""
        js_keywords = [
            'function ', 'const ', 'let ', 'var ', '=>', '=> {',
            'console.log(', 'console.error(', 'console.warn(',
            'document.', 'window.', 'require(', 'module.exports',
            'export ', 'import ', 'async ', 'await ', 'Promise(',
            'setTimeout(', 'setInterval(', 'addEventListener(',
            'class ', 'extends ', 'super(', 'this.', 'new ',
            'typeof ', 'instanceof ', '===', '!==', '==', '!=',
            'Array(', 'Object(', 'JSON.parse(', 'JSON.stringify(',
            'Math.', 'Date(', 'String(', 'Number(', 'Boolean(',
            'try {', 'catch (', 'finally {', 'throw ', 'Error('
        ]
        code_lower = code.lower()
        # Check if code contains JavaScript keywords
        keyword_count = sum(1 for keyword in js_keywords if keyword.lower() in code_lower)
        # Also check for JavaScript-style patterns
        has_function = 'function' in code_lower or '=>' in code
        has_console = 'console.' in code_lower
        has_js_comments = '//' in code and not any(cmd.startswith(('W ', 'R ', 'AI2C', 'WAIT', 'PRINT')) for cmd in code.split('\n')[:5])
        # If it has multiple JavaScript keywords or JavaScript-style structure, it's likely JavaScript
        return (keyword_count >= 2) or (has_function and has_console) or (keyword_count >= 1 and has_js_comments)
    
    def execute_python_code(self, code):
        """Execute Python code locally and capture output"""
        import io
        import sys
        from contextlib import redirect_stdout, redirect_stderr
        
        self.append_terminal(f"\n{'='*40}\n", "info")
        self.append_terminal("🐍 Executing Python Code...\n", "info")
        self.append_terminal(f"{'='*40}\n", "info")
        
        # Switch to terminal tab
        self.notebook.select(1)
        
        # Create string buffers to capture output
        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        
        # Track input() calls
        input_counter = [0]  # Use list to allow modification in nested function
        
        def custom_input(prompt=""):
            """Custom input function that waits for input from command bar"""
            input_counter[0] += 1
            # Show prompt in terminal
            if prompt:
                self.append_terminal(prompt, "info")
            
            # Set flag to indicate we're waiting for input
            self.waiting_for_python_input = True
            
            # Update status label to indicate waiting for input
            try:
                self.status_label.config(text="Waiting for input...", fg="#ffa500")
            except:
                pass
            
            # Wait for input from command bar (with timeout)
            try:
                # Wait up to 60 seconds for input
                result = self.python_input_queue.get(timeout=60)
                # Echo the entered value
                self.append_terminal(f"{result}\n", "info")
                return result
            except:
                # Timeout - use default value
                result = "0"
                self.append_terminal(f"⚠️ Input timeout, using default: 0\n", "warning")
                self.waiting_for_python_input = False
                try:
                    self.status_label.config(text="Ready", fg="#6c757d")
                except:
                    pass
                return result
        
        # Custom print function that writes directly to terminal
        def custom_print(*args, **kwargs):
            """Custom print that writes to terminal"""
            sep = kwargs.get('sep', ' ')
            end = kwargs.get('end', '\n')
            text = sep.join(str(arg) for arg in args) + end
            self.append_terminal(text, "info")
        
        # Create execution namespace with custom input and print
        exec_namespace = {
            '__name__': '__main__',
            '__builtins__': __builtins__,
            'input': custom_input,
            'print': custom_print
        }
        
        try:
            # Redirect stdout and stderr
            with redirect_stdout(stdout_buffer), redirect_stderr(stderr_buffer):
                # Execute the code
                exec(code, exec_namespace)
            
            # Get captured output
            stdout_output = stdout_buffer.getvalue()
            stderr_output = stderr_buffer.getvalue()
            
            # Display any remaining output (from stderr or direct writes)
            if stderr_output:
                self.append_terminal(stderr_output, "error")
            
            if not stdout_output and not stderr_output and input_counter[0] == 0:
                self.append_terminal("✅ Code executed successfully (no output)\n", "success")
            else:
                self.append_terminal("\n✅ Execution Complete.\n", "success")
                
        except SyntaxError as e:
            error_msg = f"❌ Syntax Error: {str(e)}\n"
            if e.lineno:
                error_msg += f"   Line {e.lineno}: {e.text}\n"
            self.append_terminal(error_msg, "error")
        except Exception as e:
            error_msg = f"❌ Execution Error: {type(e).__name__}: {str(e)}\n"
            import traceback
            tb = traceback.format_exc()
            self.append_terminal(error_msg, "error")
            self.append_terminal(tb, "error")
    
    def find_gcc_compiler(self):
        """Find available C compiler (gcc, clang, MSVC cl.exe, or TCC)"""
        # Try GCC/Clang first (standard Unix-style compilers)
        compilers = ['gcc', 'clang']
        for compiler in compilers:
            try:
                result = subprocess.run([compiler, '--version'], 
                                       capture_output=True, 
                                       timeout=5,
                                       text=True)
                if result.returncode == 0 or 'gcc' in result.stdout.lower() or 'clang' in result.stdout.lower():
                    return ('gcc', compiler)
            except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
                continue
        
        # Try Windows-specific paths for GCC/MinGW
        if os.name == 'nt':
            mingw_paths = [
                r'C:\MinGW\bin\gcc.exe',
                r'C:\MinGW-w64\bin\gcc.exe',
                r'C:\Program Files\mingw-w64\bin\gcc.exe',
                r'C:\TDM-GCC-64\bin\gcc.exe'
            ]
            for path in mingw_paths:
                if os.path.exists(path):
                    return ('gcc', path)
        
        # Try MSVC (cl.exe) - Microsoft Visual C++
        if os.name == 'nt':
            # Try to find cl.exe in common Visual Studio paths
            vs_paths = [
                r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC',
                r'C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Tools\MSVC',
                r'C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Tools\MSVC',
                r'C:\Program Files (x86)\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC',
                r'C:\Program Files (x86)\Microsoft Visual Studio\2022\Professional\VC\Tools\MSVC',
                r'C:\Program Files (x86)\Microsoft Visual Studio\2022\Enterprise\VC\Tools\MSVC',
                r'C:\Program Files\Microsoft Visual Studio\2019\Community\VC\Tools\MSVC',
                r'C:\Program Files (x86)\Microsoft Visual Studio\2019\Community\VC\Tools\MSVC',
            ]
            
            for vs_base in vs_paths:
                if os.path.exists(vs_base):
                    # Find the latest MSVC version
                    try:
                        versions = [d for d in os.listdir(vs_base) if os.path.isdir(os.path.join(vs_base, d))]
                        if versions:
                            latest_version = sorted(versions, reverse=True)[0]
                            cl_path = os.path.join(vs_base, latest_version, 'bin', 'Hostx64', 'x64', 'cl.exe')
                            if os.path.exists(cl_path):
                                return ('msvc', cl_path)
                            # Try Hostx86
                            cl_path = os.path.join(vs_base, latest_version, 'bin', 'Hostx86', 'x86', 'cl.exe')
                            if os.path.exists(cl_path):
                                return ('msvc', cl_path)
                    except:
                        continue
            
            # Try cl.exe in PATH (if Visual Studio Developer Command Prompt is active)
            try:
                result = subprocess.run(['cl'], 
                                       capture_output=True, 
                                       timeout=3,
                                       text=True)
                # MSVC cl.exe shows usage info even with no args
                if 'Microsoft (R) C/C++' in result.stderr or 'Microsoft (R) C/C++' in result.stdout:
                    return ('msvc', 'cl')
            except:
                pass
        
        # Try Tiny C Compiler (TCC) - lightweight alternative
        tcc_paths = ['tcc', 'tcc.exe']
        if os.name == 'nt':
            tcc_paths.extend([
                r'C:\tcc\tcc.exe',
                r'C:\Program Files\tcc\tcc.exe',
            ])
        
        for tcc in tcc_paths:
            try:
                result = subprocess.run([tcc, '-version'], 
                                       capture_output=True, 
                                       timeout=3,
                                       text=True)
                if result.returncode == 0 or 'tiny c compiler' in result.stdout.lower() or 'tiny c compiler' in result.stderr.lower():
                    return ('tcc', tcc)
            except:
                # Try to find tcc.exe in common locations
                if os.name == 'nt':
                    for tcc_path in [r'C:\tcc\tcc.exe', r'C:\Program Files\tcc\tcc.exe']:
                        if os.path.exists(tcc_path):
                            return ('tcc', tcc_path)
        
        return None
    
    def execute_c_code(self, code):
        """Compile and execute C code"""
        self.append_terminal(f"\n{'='*40}\n", "info")
        self.append_terminal("🔧 Compiling C Code...\n", "info")
        self.append_terminal(f"{'='*40}\n", "info")
        
        # Switch to terminal tab
        self.notebook.select(1)
        
        # Find C compiler
        compiler_result = self.find_gcc_compiler()
        if not compiler_result:
            self.append_terminal("❌ Error: No C compiler found!\n", "error")
            self.append_terminal("Available options:\n", "info")
            self.append_terminal("1. Install MinGW (GCC): https://sourceforge.net/projects/mingw/\n", "info")
            self.append_terminal("2. Install Visual Studio (includes MSVC cl.exe)\n", "info")
            self.append_terminal("3. Install Tiny C Compiler (TCC): https://bellard.org/tcc/\n", "info")
            self.append_terminal("4. Install Clang: https://releases.llvm.org/\n", "info")
            return
        
        compiler_type, compiler = compiler_result
        self.append_terminal(f"✅ Found compiler: {compiler} ({compiler_type})\n", "success")
        
        # Create temporary directory for compilation
        temp_dir = tempfile.mkdtemp()
        c_file = os.path.join(temp_dir, "program.c")
        exe_file = os.path.join(temp_dir, "program.exe" if os.name == 'nt' else "program")
        
        try:
            # Write C code to file with unbuffered I/O setup
            # Prepend code to set stdout/stderr to line-buffered for better interactive behavior
            # This ensures prompts appear immediately even when stdout is redirected
            setup_code = """#include <stdio.h>
#include <stdlib.h>

// Inject automatic fflush after printf using a macro
// This ensures prompts appear immediately even when stdout is redirected
#ifndef PRINTF_FLUSH_DEFINED
#define PRINTF_FLUSH_DEFINED

// For GCC/Clang: use statement expression to preserve return value
#ifdef __GNUC__
#define printf(...) ({ \\
    int _pf_ret = printf(__VA_ARGS__); \\
    fflush(stdout); \\
    _pf_ret; \\
})
#else
// For MSVC and others: simpler macro (may not preserve return value in all cases)
// But works for most common printf usage
#define printf(...) (printf(__VA_ARGS__), fflush(stdout), 0)
#endif

#endif // PRINTF_FLUSH_DEFINED

#ifdef __GNUC__
void __attribute__((constructor)) setup_io() {
    setvbuf(stdout, NULL, _IONBF, 0);  // Unbuffered - ensures immediate output
    setvbuf(stderr, NULL, _IONBF, 0);  // Unbuffered
    setvbuf(stdin, NULL, _IONBF, 0);   // Unbuffered input
}
#elif defined(_MSC_VER)
// MSVC: Use #pragma init_seg or call from main
// We'll add a call at the start of main instead
#else
// Other compilers: try constructor attribute
void __attribute__((constructor)) setup_io() {
    setvbuf(stdout, NULL, _IONBF, 0);  // Unbuffered
    setvbuf(stderr, NULL, _IONBF, 0);  // Unbuffered
    setvbuf(stdin, NULL, _IONBF, 0);   // Unbuffered
}
#endif

"""
            # For MSVC, we need to inject a call at the start of main
            # Check if code has a main function and inject setup call
            if compiler_type == 'msvc':
                # For MSVC, add setup call at the beginning of main
                import re
                # Find main function and add setup call
                main_pattern = r'(int\s+main\s*\([^)]*\)\s*\{)'
                if re.search(main_pattern, code):
                    setup_call = """    // Setup unbuffered I/O for interactive input
    setvbuf(stdout, NULL, _IONBF, 0);  // Unbuffered - ensures immediate output
    setvbuf(stderr, NULL, _IONBF, 0);  // Unbuffered
    setvbuf(stdin, NULL, _IONBF, 0);   // Unbuffered
    
"""
                    code = re.sub(main_pattern, r'\1\n' + setup_call, code, count=1)
                    full_code = "#include <stdio.h>\n#include <stdlib.h>\n\n" + code
                else:
                    full_code = setup_code + code
            else:
                # For GCC/Clang, use constructor attribute
                full_code = setup_code + code
            
            with open(c_file, 'w', encoding='utf-8') as f:
                f.write(full_code)
            
            self.append_terminal(f"📝 Writing code to: {c_file}\n", "info")
            
            # Compile the code based on compiler type
            if compiler_type == 'msvc':
                # MSVC (cl.exe) syntax
                # MSVC creates program.exe by default, so adjust path
                exe_file_msvc = os.path.join(temp_dir, "program.exe")
                compile_cmd = [compiler, '/Fe:' + exe_file_msvc, '/nologo', '/W3', '/EHsc', c_file]
                # MSVC needs /link for console subsystem
                compile_cmd.extend(['/link', '/SUBSYSTEM:CONSOLE'])
                exe_file = exe_file_msvc  # Use MSVC's output path
            elif compiler_type == 'tcc':
                # Tiny C Compiler syntax
                compile_cmd = [compiler, '-o', exe_file, c_file]
            else:
                # GCC/Clang syntax
                compile_cmd = [compiler, '-o', exe_file, c_file, '-std=c11', '-Wall']
                if os.name == 'nt':
                    # On Windows, add console subsystem
                    compile_cmd.extend(['-mconsole'])
                    # Add flag to help with I/O buffering (if supported)
                    # Note: We can't force unbuffered I/O at compile time, but we'll handle it in execution
            
            self.append_terminal(f"🔨 Compiling with: {' '.join(compile_cmd)}\n", "info")
            
            # Set up environment for compilation
            env = os.environ.copy()
            
            # For MinGW/GCC on Windows, add the compiler's bin directory to PATH
            # This ensures DLLs like libgcc_s_dw2-1.dll, libstdc++-6.dll can be found
            if (compiler_type == 'gcc' or compiler_type == 'mingw') and os.name == 'nt':
                if os.path.isabs(compiler):  # If compiler is a full path
                    compiler_bin_dir = os.path.dirname(compiler)
                    current_path = env.get('PATH', '')
                    # Add to PATH if not already there
                    if compiler_bin_dir not in current_path:
                        env['PATH'] = f"{compiler_bin_dir};{current_path}"
                        self.append_terminal(f"📁 Added to PATH: {compiler_bin_dir}\n", "info")
            
            # For MSVC, we might need to set up the Visual Studio environment
            if compiler_type == 'msvc' and os.name == 'nt':
                # Try to find and run vcvarsall.bat to set up environment
                # For now, just try with current environment
                # In production, you might want to call vcvarsall.bat first
                pass
            
            # Try to capture errors with proper encoding
            # Use UTF-8 with error replacement to handle encoding issues
            compile_result = subprocess.run(
                compile_cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=temp_dir,
                env=env,
                encoding='utf-8',
                errors='replace'  # Replace encoding errors instead of failing
            )
            
            if compile_result.returncode != 0:
                # Compilation failed
                self.append_terminal("❌ Compilation Error:\n", "error")
                self.append_terminal(f"Return code: {compile_result.returncode}\n", "error")
                
                # Try to decode with different encodings if needed
                error_output = ""
                if compile_result.stderr:
                    error_output += compile_result.stderr
                elif compile_result.stdout:
                    # Sometimes errors go to stdout
                    error_output += compile_result.stdout
                
                if error_output:
                    self.append_terminal(error_output, "error")
                else:
                    # No error output captured - this might indicate a system-level issue
                    self.append_terminal("(No error message captured - this might indicate a system-level issue)\n", "warning")
                    self.append_terminal("Common causes:\n", "info")
                    self.append_terminal("  - Missing DLL files (libgcc_s_dw2-1.dll, libstdc++-6.dll, etc.)\n", "info")
                    self.append_terminal("  - MinGW installation incomplete\n", "info")
                    self.append_terminal("  - PATH issues\n", "info")
                    self.append_terminal(f"  - Try running manually: {' '.join(compile_cmd)}\n", "info")
                
                # Provide helpful hints based on compiler type
                if compiler_type == 'msvc':
                    self.append_terminal("\n💡 Tip: MSVC requires Visual Studio Developer Command Prompt environment.\n", "warning")
                    self.append_terminal("   Try running from 'Developer Command Prompt for VS' or install MinGW/GCC.\n", "info")
                elif compiler_type == 'gcc' or compiler_type == 'mingw':
                    self.append_terminal("\n💡 Tip: For MinGW/GCC issues, try:\n", "warning")
                    self.append_terminal("   1. Verify installation: gcc --version\n", "info")
                    self.append_terminal("   2. Check if DLLs are in PATH\n", "info")
                    self.append_terminal("   3. Reinstall MinGW if needed\n", "info")
                
                return
            
            self.append_terminal("✅ Compilation successful!\n", "success")
            self.append_terminal(f"{'='*40}\n", "info")
            self.append_terminal("🚀 Executing program...\n", "info")
            self.append_terminal(f"{'='*40}\n", "info")
            
            # Check if program might be waiting for input
            input_functions = ['scanf', 'getchar', 'gets', 'fgets', 'getc', 'fgetc', 'read', 'input']
            might_need_input = any(func in code for func in input_functions)
            
            # Execute the compiled program
            if might_need_input:
                # Use interactive mode with Popen for programs that need input
                # Don't show interactive message yet - wait for program output first
                
                try:
                    # Clean up any previous process
                    if self.c_process:
                        try:
                            self.c_process.terminate()
                            self.c_process.wait(timeout=1)
                        except:
                            pass
                    
                    # Start process with interactive stdin/stdout
                    # Use unbuffered mode for better interactive behavior
                    self.c_process = subprocess.Popen(
                        [exe_file],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        cwd=temp_dir,
                        encoding='utf-8',
                        errors='replace',
                        bufsize=0  # Unbuffered
                    )
                    
                    # Make stdout and stderr non-blocking on Windows
                    try:
                        import sys
                        if sys.platform == 'win32':
                            # On Windows, try to set non-blocking mode
                            import msvcrt
                            # Get file handles
                            stdout_handle = msvcrt.get_osfhandle(self.c_process.stdout.fileno())
                            stderr_handle = msvcrt.get_osfhandle(self.c_process.stderr.fileno())
                            # Note: Windows pipes are blocking by default, but we'll handle it with timeouts
                    except:
                        pass
                    
                    # Start thread to read output
                    def read_process_output():
                        import time
                        import queue
                        import sys
                        try:
                            # Use a queue to collect output from reading threads
                            output_queue = queue.Queue()
                            buffer = ""
                            
                            def read_stdout_worker():
                                """Read stdout continuously - handles both line-based and character-based output"""
                                try:
                                    partial_line = ""
                                    last_char_time = time.time()
                                    while self.c_process and self.c_process.poll() is None:
                                        try:
                                            # Read character by character to catch prompts without newlines
                                            char = self.c_process.stdout.read(1)
                                            if char:
                                                partial_line += char
                                                last_char_time = time.time()
                                                
                                                # If we get a newline, send the complete line immediately
                                                if char == '\n':
                                                    output_queue.put(('stdout', partial_line))
                                                    partial_line = ""
                                                # Check if buffer ends with a prompt pattern - flush immediately
                                                elif partial_line.endswith(': ') or partial_line.endswith('? ') or partial_line.endswith('> '):
                                                    # Complete prompt detected, send it immediately
                                                    output_queue.put(('stdout', partial_line))
                                                    partial_line = ""
                                                    last_char_time = time.time()
                                                # Also check for ':' at end (might be incomplete prompt)
                                                elif partial_line.endswith(':') and len(partial_line) > 5:
                                                    # Might be a prompt ending with just ':', wait a tiny bit then flush
                                                    time.sleep(0.05)  # Very short wait
                                                    # Check if more chars came
                                                    if time.time() - last_char_time > 0.1:
                                                        # No new chars, flush it
                                                        output_queue.put(('stdout', partial_line))
                                                        partial_line = ""
                                                        last_char_time = time.time()
                                            else:
                                                # EOF or no data - flush any partial line
                                                if partial_line:
                                                    output_queue.put(('stdout', partial_line))
                                                    partial_line = ""
                                                if not char:
                                                    break
                                            
                                            # Periodically check if we should flush partial line
                                            # Use a shorter timeout to catch prompts faster
                                            if partial_line:
                                                time_since_last = time.time() - last_char_time
                                                # Check if it looks like a complete prompt
                                                looks_complete = (partial_line.endswith(': ') or 
                                                                  partial_line.endswith('? ') or
                                                                  partial_line.endswith('> ') or
                                                                  (partial_line.endswith(':') and len(partial_line) > 5))
                                                
                                                # Flush immediately if it looks complete (no wait needed)
                                                if looks_complete:
                                                    output_queue.put(('stdout', partial_line))
                                                    partial_line = ""
                                                    last_char_time = time.time()
                                                elif time_since_last > 0.2:
                                                    # If it doesn't look complete but we've waited, flush anyway
                                                    # This ensures we don't miss output
                                                    output_queue.put(('stdout', partial_line))
                                                    partial_line = ""
                                                    last_char_time = time.time()
                                            
                                            # Small sleep to avoid busy waiting
                                            if not char:
                                                time.sleep(0.01)
                                        except Exception as e:
                                            if self.c_process and self.c_process.poll() is None:
                                                # Flush partial line on error
                                                if partial_line:
                                                    output_queue.put(('stdout', partial_line))
                                                    partial_line = ""
                                                time.sleep(0.1)
                                            else:
                                                break
                                    # Flush any remaining partial line
                                    if partial_line:
                                        output_queue.put(('stdout', partial_line))
                                except:
                                    pass
                            
                            def read_stderr_worker():
                                """Read stderr continuously"""
                                try:
                                    while self.c_process and self.c_process.poll() is None:
                                        try:
                                            line = self.c_process.stderr.readline()
                                            if line:
                                                output_queue.put(('stderr', line))
                                            else:
                                                break
                                        except:
                                            break
                                except:
                                    pass
                            
                            # Start reading threads
                            stdout_thread = threading.Thread(target=read_stdout_worker, daemon=True)
                            stderr_thread = threading.Thread(target=read_stderr_worker, daemon=True)
                            stdout_thread.start()
                            stderr_thread.start()
                            
                            # Process output from queue
                            # Since we're reading line by line now, process lines directly
                            first_output_received = False
                            interactive_message_shown = False
                            read_start_time = time.time()  # Track when we started processing
                            
                            while self.c_process and self.c_process.poll() is None:
                                try:
                                    # Get output line with shorter timeout for faster response
                                    try:
                                        stream_type, line = output_queue.get(timeout=0.1)
                                        # Mark that we've received output
                                        if not first_output_received:
                                            first_output_received = True
                                        
                                        # Display the line immediately
                                        if stream_type == 'stdout':
                                            self.append_terminal(line, "info")
                                        else:
                                            self.append_terminal(line, "error")
                                        # Force GUI update immediately
                                        try:
                                            self.update_idletasks()
                                        except:
                                            pass
                                        
                                        # Show interactive message only after we've received a COMPLETE line
                                        # Check if the line ends with newline (complete) or looks like a complete prompt
                                        line_is_complete = line.endswith('\n') or line.endswith(': ') or line.endswith('? ') or line.endswith('> ')
                                        
                                        if not interactive_message_shown and first_output_received and line_is_complete:
                                            # No delay needed - prompt is already displayed
                                            interactive_message_shown = True
                                            
                                    except queue.Empty:
                                        # No output for 0.1s - check if process is still running
                                        # This is normal when program is waiting for input
                                        if self.c_process.poll() is not None:
                                            # Process has finished
                                            break
                                        
                                        # If we haven't received any output yet, wait longer
                                        # before showing interactive message (program might be starting or output is buffered)
                                        if not first_output_received:
                                            # Wait up to 2 seconds for initial output (longer wait for slower programs/buffering)
                                            if time.time() - read_start_time < 2.0:
                                                time.sleep(0.1)  # Longer sleep to give more time
                                                continue
                                            # If no output after 2s, show message anyway (program might be waiting for input)
                                            if not interactive_message_shown:
                                                interactive_message_shown = True
                                        
                                        # Continue waiting for output
                                        time.sleep(0.05)
                                except:
                                    time.sleep(0.1)
                            
                            # After process ends, continue processing queue for a bit to catch any final output
                            end_time = time.time() + 1.0  # Wait up to 1 second for final output
                            while time.time() < end_time:
                                try:
                                    stream_type, line = output_queue.get(timeout=0.1)
                                    if stream_type == 'stdout':
                                        self.append_terminal(line, "info")
                                    else:
                                        self.append_terminal(line, "error")
                                    try:
                                        self.update_idletasks()
                                    except:
                                        pass
                                    end_time = time.time() + 0.5  # Extend wait time if we got output
                                except queue.Empty:
                                    break
                            
                            # Process any remaining items in queue after process ends
                            try:
                                while True:
                                    stream_type, line = output_queue.get_nowait()
                                    if stream_type == 'stdout':
                                        self.append_terminal(line, "info")
                                    else:
                                        self.append_terminal(line, "error")
                            except queue.Empty:
                                pass
                            
                            # Process finished, read any remaining output
                            if self.c_process:
                                # Try to read any remaining data
                                try:
                                    remaining_stdout = self.c_process.stdout.read()
                                    if remaining_stdout:
                                        self.append_terminal(remaining_stdout, "info")
                                except:
                                    pass
                                
                                try:
                                    remaining_stderr = self.c_process.stderr.read()
                                    if remaining_stderr:
                                        self.append_terminal(remaining_stderr, "error")
                                except:
                                    pass
                                
                                # Check return code
                                return_code = self.c_process.returncode
                                if return_code == 0:
                                    self.append_terminal("\n✅ Program executed successfully!\n", "success")
                                else:
                                    self.append_terminal(f"\n⚠️ Program exited with code: {return_code}\n", "warning")
                            
                            self.c_process = None
                            self.waiting_for_c_input = False
                            
                            # Reset status label
                            try:
                                self.status_label.config(text="Ready", fg="#6c757d")
                            except:
                                pass
                            
                        except Exception as e:
                            self.append_terminal(f"❌ Error reading program output: {str(e)}\n", "error")
                            if self.c_process:
                                try:
                                    self.c_process.terminate()
                                except:
                                    pass
                            self.c_process = None
                            self.waiting_for_c_input = False
                            try:
                                self.status_label.config(text="Ready", fg="#6c757d")
                            except:
                                pass
                    
                    # Start output reading thread immediately
                    self.c_process_thread = threading.Thread(target=read_process_output, daemon=True)
                    self.c_process_thread.start()
                    
                    # Give the program a moment to start and output its prompt
                    # This helps capture the prompt before showing interactive message
                    import time
                    time.sleep(0.2)  # Small delay to let program start and output prompt
                    
                    # Set flag that we might need input (will be set/unset based on program behavior)
                    # The read thread will help determine when input is actually needed
                    self.waiting_for_c_input = True
                    try:
                        self.status_label.config(text="Program running - provide input if needed", fg="#ffaa00")
                    except:
                        pass
                    
                except Exception as e:
                    self.append_terminal(f"❌ Execution Error: {str(e)}\n", "error")
                    self.c_process = None
                    self.waiting_for_c_input = False
            else:
                # Non-interactive execution for programs without input
                try:
                    exec_result = subprocess.run(
                        [exe_file],
                        capture_output=True,
                        text=True,
                        timeout=30,
                        cwd=temp_dir,
                        encoding='utf-8',
                        errors='replace'
                    )
                    
                    # Display output
                    if exec_result.stdout:
                        self.append_terminal(exec_result.stdout, "info")
                    
                    if exec_result.stderr:
                        self.append_terminal(exec_result.stderr, "error")
                    
                    if exec_result.returncode == 0:
                        self.append_terminal("\n✅ Program executed successfully!\n", "success")
                    else:
                        self.append_terminal(f"\n⚠️ Program exited with code: {exec_result.returncode}\n", "warning")
                        
                except subprocess.TimeoutExpired:
                    self.append_terminal("❌ Error: Program execution timeout (30 seconds)\n", "error")
                    self.append_terminal("\n💡 Possible causes:\n", "info")
                    self.append_terminal("   - Program has an infinite loop\n", "info")
                    self.append_terminal("   - Program takes longer than 30 seconds\n", "info")
                    self.append_terminal(f"   - Try running manually: {exe_file}\n", "info")
                except Exception as e:
                    self.append_terminal(f"❌ Execution Error: {str(e)}\n", "error")
        
        except Exception as e:
            self.append_terminal(f"❌ Error: {str(e)}\n", "error")
            import traceback
            self.append_terminal(traceback.format_exc(), "error")
        
        finally:
            # Cleanup temporary files
            try:
                import time
                time.sleep(0.5)  # Give time for file handles to close
                if os.path.exists(exe_file):
                    try:
                        os.remove(exe_file)
                    except:
                        pass
                if os.path.exists(c_file):
                    try:
                        os.remove(c_file)
                    except:
                        pass
                if os.path.exists(temp_dir):
                    try:
                        os.rmdir(temp_dir)
                    except:
                        pass
            except:
                pass
    
    def find_nodejs(self):
        """Find Node.js executable"""
        # Try common Node.js executable names
        node_names = ['node', 'nodejs']
        if os.name == 'nt':
            node_names.extend(['node.exe'])
        
        # Check PATH first
        for node_name in node_names:
            node_path = shutil.which(node_name)
            if node_path:
                return node_path
        
        # Check common Windows installation paths
        if os.name == 'nt':
            common_paths = [
                r'C:\Program Files\nodejs\node.exe',
                r'C:\Program Files (x86)\nodejs\node.exe',
                os.path.expanduser(r'~\AppData\Roaming\npm\node.exe'),
            ]
            for path in common_paths:
                if os.path.exists(path):
                    return path
        
        return None
    
    def execute_javascript_code(self, code):
        """Execute JavaScript code using Node.js with interactive input support"""
        self.append_terminal(f"\n{'='*40}\n", "info")
        self.append_terminal("🟨 Executing JavaScript Code...\n", "info")
        self.append_terminal(f"{'='*40}\n", "info")
        
        # Switch to terminal tab
        self.notebook.select(1)
        
        # Find Node.js
        node_path = self.find_nodejs()
        if not node_path:
            self.append_terminal("❌ Error: Node.js not found!\n", "error")
            self.append_terminal("Please install Node.js from https://nodejs.org/\n", "info")
            self.append_terminal("After installation, restart the application.\n", "info")
            return
        
        self.append_terminal(f"✅ Found Node.js: {node_path}\n", "success")
        
        # Create temporary file for JavaScript code
        temp_dir = tempfile.mkdtemp()
        js_file = os.path.join(temp_dir, "program.js")
        
        try:
            # Write JavaScript code directly (no wrapper for now to avoid issues)
            with open(js_file, 'w', encoding='utf-8') as f:
                f.write(code)
            
            self.append_terminal(f"📝 Writing code to: {js_file}\n", "info")
            self.append_terminal(f"🚀 Executing with Node.js...\n\n", "info")
            
            # Check if program might be waiting for input
            input_functions = ['readline', 'prompt(', 'readlineSync', 'input(', 'question(', 'readline.createInterface']
            might_need_input = any(func in code for func in input_functions)
            
            # For simple programs, try non-interactive first (faster and simpler)
            # Use interactive mode only if input is detected or if non-interactive fails
            if not might_need_input:
                # Try non-interactive execution first
                try:
                    exec_result = subprocess.run(
                        [node_path, js_file],
                        capture_output=True,
                        text=True,
                        timeout=60,
                        cwd=temp_dir,
                        encoding='utf-8',
                        errors='replace'
                    )
                    
                    # Display output immediately
                    if exec_result.stdout:
                        self.append_terminal(exec_result.stdout, "info")
                    
                    if exec_result.stderr:
                        self.append_terminal(exec_result.stderr, "error")
                    
                    if exec_result.returncode == 0:
                        self.append_terminal("\n✅ JavaScript code executed successfully!\n", "success")
                    else:
                        self.append_terminal(f"\n⚠️ Program exited with code: {exec_result.returncode}\n", "warning")
                    
                    # Cleanup
                    try:
                        import time
                        time.sleep(0.1)
                        if os.path.exists(js_file):
                            os.remove(js_file)
                        if os.path.exists(temp_dir):
                            os.rmdir(temp_dir)
                    except:
                        pass
                    return
                        
                except subprocess.TimeoutExpired:
                    # If it times out, it might need interactive mode
                    self.append_terminal("⚠️ Program timed out, switching to interactive mode...\n", "warning")
                    might_need_input = True
                except Exception as e:
                    self.append_terminal(f"❌ Error in non-interactive mode: {str(e)}\n", "error")
                    self.append_terminal("Trying interactive mode...\n", "info")
                    might_need_input = True
            
            # Execute the JavaScript program with interactive mode
            if might_need_input:
                # Use interactive mode with Popen for programs that need input
                try:
                    # Clean up any previous process
                    if self.js_process:
                        try:
                            self.js_process.terminate()
                            self.js_process.wait(timeout=1)
                        except:
                            pass
                    
                    # Start process with interactive stdin/stdout
                    try:
                        # Set environment to ensure proper output flushing
                        env = os.environ.copy()
                        env['NODE_NO_READLINE'] = '0'  # Keep readline enabled
                        
                        self.js_process = subprocess.Popen(
                            [node_path, js_file],
                            stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                            cwd=temp_dir,
                            encoding='utf-8',
                            errors='replace',
                            bufsize=1,  # Line buffered (better for Windows)
                            env=env,
                            universal_newlines=True
                        )
                        
                        # Check if process started successfully
                        import time
                        time.sleep(0.05)  # Give process a moment to start
                        
                        # Note: Don't check poll() immediately - let the reading thread handle it
                        # Some programs finish very quickly and that's OK
                    
                    except Exception as e:
                        self.append_terminal(f"❌ Failed to start Node.js process: {str(e)}\n", "error")
                        import traceback
                        self.append_terminal(traceback.format_exc(), "error")
                        return
                    
                    # Start thread to read output
                    def read_js_output(js_file_path, temp_dir_path):
                        import time
                        import queue
                        try:
                            output_queue = queue.Queue()
                            
                            def read_stdout_worker():
                                """Read stdout continuously - handles prompts without newlines"""
                                try:
                                    buffer = ""
                                    last_char_time = time.time()
                                    
                                    while self.js_process and self.js_process.poll() is None:
                                        try:
                                            # Read one character at a time
                                            # This will block, but we'll process as we go
                                            char = self.js_process.stdout.read(1)
                                            
                                            if char:
                                                buffer += char
                                                last_char_time = time.time()
                                                
                                                # If we get a newline, send complete line
                                                if char == '\n':
                                                    output_queue.put(('stdout', buffer))
                                                    buffer = ""
                                                # Check if buffer ends with a prompt pattern
                                                elif buffer.endswith(': ') or buffer.endswith('? ') or buffer.endswith('> '):
                                                    # Complete prompt detected, send it
                                                    output_queue.put(('stdout', buffer))
                                                    buffer = ""
                                                # Also check for ':' at end (might be incomplete prompt)
                                                elif buffer.endswith(':') and len(buffer) > 10:
                                                    # Might be a prompt, but wait a bit more
                                                    # If no more chars come soon, flush it
                                                    time.sleep(0.1)  # Small wait
                                                    # Check again
                                                    try:
                                                        # Try to peek at next char (non-blocking check)
                                                        # Since we can't peek, just flush if it's been a while
                                                        if time.time() - last_char_time > 0.3:
                                                            output_queue.put(('stdout', buffer))
                                                            buffer = ""
                                                    except:
                                                        pass
                                            else:
                                                # EOF or process ended
                                                if buffer:
                                                    output_queue.put(('stdout', buffer))
                                                    buffer = ""
                                                break
                                        except Exception as e:
                                            # If read fails, flush buffer and check process status
                                            if buffer:
                                                output_queue.put(('stdout', buffer))
                                                buffer = ""
                                            if self.js_process.poll() is not None:
                                                break
                                            time.sleep(0.1)
                                    
                                    # Flush any remaining buffer
                                    if buffer:
                                        output_queue.put(('stdout', buffer))
                                    
                                    # Try to read any remaining data
                                    try:
                                        if self.js_process and self.js_process.stdout:
                                            remaining = self.js_process.stdout.read()
                                            if remaining:
                                                output_queue.put(('stdout', remaining))
                                    except:
                                        pass
                                except Exception as e:
                                    # On any error, try to get remaining output
                                    try:
                                        if self.js_process and self.js_process.stdout:
                                            remaining = self.js_process.stdout.read()
                                            if remaining:
                                                output_queue.put(('stdout', remaining))
                                    except:
                                        pass
                            
                            def read_stderr_worker():
                                """Read stderr continuously"""
                                try:
                                    while self.js_process and self.js_process.poll() is None:
                                        try:
                                            line = self.js_process.stderr.readline()
                                            if line:
                                                output_queue.put(('stderr', line))
                                            else:
                                                break
                                        except:
                                            break
                                except:
                                    pass
                            
                            # Start reading threads
                            stdout_thread = threading.Thread(target=read_stdout_worker, daemon=True)
                            stderr_thread = threading.Thread(target=read_stderr_worker, daemon=True)
                            stdout_thread.start()
                            stderr_thread.start()
                            
                            # Process output from queue
                            first_output_received = False
                            read_start_time = time.time()
                            max_wait_time = 3.0  # Maximum time to wait for initial output
                            no_output_warning_shown = False
                            
                            # Wait for threads to start and process to potentially finish
                            time.sleep(0.2)  # Give process time to start and produce output
                            
                            # Check if process already finished
                            process_finished = False
                            if self.js_process and self.js_process.poll() is not None:
                                process_finished = True
                            
                            while self.js_process:
                                try:
                                    # Check if process finished
                                    if self.js_process.poll() is not None:
                                        process_finished = True
                                    
                                    try:
                                        # Try to get output with shorter timeout
                                        stream_type, line = output_queue.get(timeout=0.2)
                                        if not first_output_received:
                                            first_output_received = True
                                            no_output_warning_shown = False
                                        
                                        if stream_type == 'stdout':
                                            self.append_terminal(line, "info")
                                        else:
                                            self.append_terminal(line, "error")
                                        
                                        try:
                                            self.update_idletasks()
                                        except:
                                            pass
                                        
                                        # Reset wait time if we got output
                                        read_start_time = time.time()
                                        
                                    except queue.Empty:
                                        # No output available
                                        if process_finished:
                                            # Process finished, wait a bit more for any final output
                                            time.sleep(0.3)
                                            # Try to get any remaining output
                                            try:
                                                while True:
                                                    stream_type, line = output_queue.get_nowait()
                                                    if stream_type == 'stdout':
                                                        self.append_terminal(line, "info")
                                                    else:
                                                        self.append_terminal(line, "error")
                                            except queue.Empty:
                                                pass
                                            break
                                        
                                        # If no output for a while and process is running, it might be waiting for input
                                        elapsed = time.time() - read_start_time
                                        if elapsed > max_wait_time and not first_output_received and not no_output_warning_shown:
                                            # Process might be waiting for input - show helpful message
                                            self.append_terminal("💡 Program appears to be waiting for input.\n", "info")
                                            self.append_terminal("   Use the command bar below to provide input.\n", "info")
                                            no_output_warning_shown = True
                                            # Continue waiting - don't break
                                        
                                        # Continue waiting for output
                                        time.sleep(0.1)
                                except Exception as e:
                                    if process_finished:
                                        break
                                    time.sleep(0.1)
                                
                                # Break if process finished and we've processed all output
                                if process_finished:
                                    break
                            
                            # Process remaining output after process ends
                            end_time = time.time() + 1.0
                            while time.time() < end_time:
                                try:
                                    stream_type, line = output_queue.get(timeout=0.1)
                                    if stream_type == 'stdout':
                                        self.append_terminal(line, "info")
                                    else:
                                        self.append_terminal(line, "error")
                                    try:
                                        self.update_idletasks()
                                    except:
                                        pass
                                    end_time = time.time() + 0.5
                                except queue.Empty:
                                    break
                            
                            # Process any remaining items
                            try:
                                while True:
                                    stream_type, line = output_queue.get_nowait()
                                    if stream_type == 'stdout':
                                        self.append_terminal(line, "info")
                                    else:
                                        self.append_terminal(line, "error")
                            except queue.Empty:
                                pass
                            
                            # Read any remaining output
                            if self.js_process:
                                try:
                                    remaining_stdout = self.js_process.stdout.read()
                                    if remaining_stdout:
                                        self.append_terminal(remaining_stdout, "info")
                                except:
                                    pass
                                
                                try:
                                    remaining_stderr = self.js_process.stderr.read()
                                    if remaining_stderr:
                                        self.append_terminal(remaining_stderr, "error")
                                except:
                                    pass
                                
                                return_code = self.js_process.returncode
                                if return_code == 0:
                                    self.append_terminal("\n✅ JavaScript code executed successfully!\n", "success")
                                else:
                                    self.append_terminal(f"\n⚠️ Program exited with code: {return_code}\n", "warning")
                            
                            self.js_process = None
                            self.waiting_for_js_input = False
                            
                            # Cleanup temporary files after process finishes
                            try:
                                import time
                                time.sleep(0.1)
                                if os.path.exists(js_file_path):
                                    try:
                                        os.remove(js_file_path)
                                    except:
                                        pass
                                if os.path.exists(temp_dir_path):
                                    try:
                                        os.rmdir(temp_dir_path)
                                    except:
                                        pass
                            except:
                                pass
                            
                            try:
                                self.status_label.config(text="Ready", fg="#6c757d")
                            except:
                                pass
                            
                        except Exception as e:
                            self.append_terminal(f"❌ Error reading program output: {str(e)}\n", "error")
                            if self.js_process:
                                try:
                                    self.js_process.terminate()
                                except:
                                    pass
                            self.js_process = None
                            self.waiting_for_js_input = False
                            
                            # Cleanup temporary files on error
                            try:
                                import time
                                time.sleep(0.1)
                                if os.path.exists(js_file_path):
                                    try:
                                        os.remove(js_file_path)
                                    except:
                                        pass
                                if os.path.exists(temp_dir_path):
                                    try:
                                        os.rmdir(temp_dir_path)
                                    except:
                                        pass
                            except:
                                pass
                            
                            try:
                                self.status_label.config(text="Ready", fg="#6c757d")
                            except:
                                pass
                    
                    # Start output reading thread immediately
                    self.js_process_thread = threading.Thread(target=read_js_output, args=(js_file, temp_dir), daemon=True)
                    self.js_process_thread.start()
                    
                    # Give the program a moment to start and produce initial output
                    import time
                    time.sleep(0.3)
                    
                    # Verify process is still running
                    if self.js_process and self.js_process.poll() is None:
                        # Process is running
                        self.waiting_for_js_input = True
                        try:
                            self.status_label.config(text="Program running - provide input if needed", fg="#ffaa00")
                        except:
                            pass
                    else:
                        # Process finished immediately - might be an error
                        try:
                            stdout, stderr = self.js_process.communicate(timeout=1)
                            if stderr:
                                self.append_terminal(f"❌ Error: {stderr}\n", "error")
                            if stdout:
                                self.append_terminal(stdout, "info")
                        except:
                            pass
                        self.js_process = None
                        self.waiting_for_js_input = False
                    
                except Exception as e:
                    self.append_terminal(f"❌ Execution Error: {str(e)}\n", "error")
                    self.js_process = None
                    self.waiting_for_js_input = False
                    import traceback
                    self.append_terminal(traceback.format_exc(), "error")
            else:
                # Non-interactive execution for programs without input
                try:
                    exec_result = subprocess.run(
                        [node_path, js_file],
                        capture_output=True,
                        text=True,
                        timeout=60,  # Increased timeout for non-interactive programs
                        cwd=temp_dir,
                        encoding='utf-8',
                        errors='replace'
                    )
                    
                    # Display output
                    if exec_result.stdout:
                        self.append_terminal(exec_result.stdout, "info")
                    
                    if exec_result.stderr:
                        self.append_terminal(exec_result.stderr, "error")
                    
                    if exec_result.returncode == 0:
                        self.append_terminal("\n✅ JavaScript code executed successfully!\n", "success")
                    else:
                        self.append_terminal(f"\n⚠️ Program exited with code: {exec_result.returncode}\n", "warning")
                        
                except subprocess.TimeoutExpired:
                    self.append_terminal("❌ Error: Program execution timeout (60 seconds)\n", "error")
                    self.append_terminal("\n💡 Possible causes:\n", "info")
                    self.append_terminal("   - Program has an infinite loop\n", "info")
                    self.append_terminal("   - Program takes longer than 60 seconds\n", "info")
                    self.append_terminal("   - Program might be waiting for input (try adding readline support)\n", "info")
                except Exception as e:
                    self.append_terminal(f"❌ Execution Error: {str(e)}\n", "error")
                    import traceback
                    self.append_terminal(traceback.format_exc(), "error")
        
        except Exception as e:
            self.append_terminal(f"❌ Error: {str(e)}\n", "error")
            import traceback
            self.append_terminal(traceback.format_exc(), "error")
        
        finally:
            # Cleanup temporary files (only if not interactive)
            if not might_need_input:
                try:
                    import time
                    time.sleep(0.1)
                    if os.path.exists(js_file):
                        try:
                            os.remove(js_file)
                        except:
                            pass
                    if os.path.exists(temp_dir):
                        try:
                            os.rmdir(temp_dir)
                        except:
                            pass
                except:
                    pass
    
    def send_input(self):
        """Override to handle Python input and C program input from command bar"""
        cmd = self.input_var.get().strip()
        if not cmd:
            return
        
        # Check if we're waiting for C program input
        if self.waiting_for_c_input and self.c_process:
            try:
                # Check if process is still running
                if self.c_process.poll() is not None:
                    # Process has finished
                    self.waiting_for_c_input = False
                    self.c_process = None
                    self.append_terminal("⚠️ Program has already finished.\n", "warning")
                    self.input_var.set("")
                    try:
                        self.status_label.config(text="Ready", fg="#6c757d")
                    except:
                        pass
                    return
                
                # Send input to C program
                if self.c_process.stdin:
                    # Write string directly since subprocess was opened with text=True
                    input_to_send = cmd + "\n"
                    self.c_process.stdin.write(input_to_send)
                    self.c_process.stdin.flush()
                    # Echo input more visibly
                    self.append_terminal(f"📥 Input: {cmd}\n", "info")
                    self.input_var.set("")
                    # Keep waiting_for_c_input True in case more input is needed
                    try:
                        self.status_label.config(text="Input sent - waiting for output...", fg="#ffaa00")
                    except:
                        pass
                    # Give a small delay to allow output to be generated
                    import time
                    time.sleep(0.05)
                    return
                else:
                    self.append_terminal("⚠️ Program stdin is closed.\n", "warning")
                    self.waiting_for_c_input = False
                    self.input_var.set("")
                    return
            except (BrokenPipeError, OSError, ValueError) as e:
                self.append_terminal(f"❌ Error sending input to program: {str(e)}\n", "error")
                self.waiting_for_c_input = False
                if self.c_process:
                    try:
                        self.c_process.terminate()
                    except:
                        pass
                self.c_process = None
                self.input_var.set("")
                try:
                    self.status_label.config(text="Ready", fg="#6c757d")
                except:
                    pass
                return
        
        # Check if we're waiting for JavaScript program input
        if self.waiting_for_js_input and self.js_process:
            try:
                # Check if process is still running
                if self.js_process.poll() is not None:
                    # Process has finished
                    self.waiting_for_js_input = False
                    self.js_process = None
                    self.append_terminal("⚠️ Program has already finished.\n", "warning")
                    self.input_var.set("")
                    try:
                        self.status_label.config(text="Ready", fg="#6c757d")
                    except:
                        pass
                    return
                
                # Send input to JavaScript program
                if self.js_process.stdin:
                    # Write string directly since subprocess was opened with text=True
                    input_to_send = cmd + "\n"
                    self.js_process.stdin.write(input_to_send)
                    self.js_process.stdin.flush()
                    # Echo input more visibly
                    self.append_terminal(f"📥 Input: {cmd}\n", "info")
                    self.input_var.set("")
                    # Keep waiting_for_js_input True in case more input is needed
                    try:
                        self.status_label.config(text="Input sent - waiting for output...", fg="#ffaa00")
                    except:
                        pass
                    # Give a small delay to allow output to be generated
                    import time
                    time.sleep(0.05)
                    return
                else:
                    self.append_terminal("⚠️ Program stdin is closed.\n", "warning")
                    self.waiting_for_js_input = False
                    self.input_var.set("")
                    return
            except (BrokenPipeError, OSError, ValueError) as e:
                self.append_terminal(f"❌ Error sending input to program: {str(e)}\n", "error")
                self.waiting_for_js_input = False
                if self.js_process:
                    try:
                        self.js_process.terminate()
                    except:
                        pass
                self.js_process = None
                self.input_var.set("")
                try:
                    self.status_label.config(text="Ready", fg="#6c757d")
                except:
                    pass
                return
        
        # Check if we're waiting for Python input
        if self.waiting_for_python_input:
            # Provide input to Python code
            self.python_input_queue.put(cmd)
            self.input_var.set("")
            self.waiting_for_python_input = False
            # Reset status label
            try:
                self.status_label.config(text="Ready", fg="#6c757d")
            except:
                pass
            return
        
        # Otherwise, call parent's send_input for other commands
        super().send_input()
    
    def run_i2c_commands(self):
        """Parse and send I2C commands line by line, or execute Python/C code"""
        code = self.code_text.get("1.0", tk.END).strip()
        
        if not code:
            self.append_terminal("⚠️ Warning: No commands to run!\n", "warning")
            return
        
        # Get selected language from dropdown
        selected_language = self.language_var.get() if self.language_var else "I2C Commands"
        
        # Auto-detect if language is set to "I2C Commands" but code looks like Python, C, or JavaScript
        if selected_language == "I2C Commands":
            if self.is_python_code(code):
                selected_language = "Python"
            elif self.is_c_code(code):
                selected_language = "C"
            elif self.is_javascript_code(code):
                selected_language = "JavaScript"
        
        # Execute based on selected language
        if selected_language == "Python":
            # Execute Python code locally
            threading.Thread(target=self.execute_python_code, args=(code,), daemon=True).start()
            return
        elif selected_language == "C":
            # Compile and execute C code
            threading.Thread(target=self.execute_c_code, args=(code,), daemon=True).start()
            return
        elif selected_language == "JavaScript":
            # Execute JavaScript code
            threading.Thread(target=self.execute_javascript_code, args=(code,), daemon=True).start()
            return
            
        # Otherwise, treat as I2C commands
        if not self.serial_conn or not self.serial_conn.is_open:
            self.append_terminal("❌ Error: Serial port not connected!\n", "error")
            return

        self.append_terminal(f"\n{'='*40}\n", "info")
        self.append_terminal("🚀 Sending I2C Sequence...\n", "info")
        self.append_terminal(f"{'='*40}\n", "info")
        
        # Switch to terminal tab
        self.notebook.select(1)
        
        lines = code.split('\n')
        threading.Thread(target=self._send_lines_thread, args=(lines,), daemon=True).start()

    def _send_lines_thread(self, lines):
        """Thread to send lines sequentially"""
        try:
            for line in lines:
                cmd = line.strip()
                # Skip empty lines or comments
                if not cmd or cmd.startswith('#') or cmd.startswith('//'):
                    continue
                
                # Strip inline comments
                if '#' in cmd:
                    cmd = cmd.split('#')[0].strip()
                if '//' in cmd:
                    cmd = cmd.split('//')[0].strip()
                
                if not cmd:
                    continue

                # Handle Special Commands
                if cmd.upper().startswith("WAIT"):
                    try:
                        seconds = float(cmd.split()[1])
                        self.append_terminal(f"⏳ Waiting {seconds}s...\n", "warning")
                        time.sleep(seconds)
                    except:
                        time.sleep(0.5)
                    continue
                
                if cmd.upper().startswith("PRINT"):
                    msg = cmd[6:].strip()
                    self.append_terminal(f"ℹ️ {msg}\n", "success")
                    continue

                # self.append_terminal(f"📤 Sent: {cmd}\n", "info") # Disabled echo per user request ("NEED ONLY THIS")
                
                # Send command to serial
                try:
                    # Append newline for firmware processing
                    full_cmd = cmd + "\n"
                    self.serial_conn.write(full_cmd.encode('utf-8'))
                    
                    # Wait a bit between commands for device to process
                    time.sleep(0.05) 
                    
                except Exception as e:
                    self.append_terminal(f"❌ Write Error: {str(e)}\n", "error")
                    break
            
            self.append_terminal("\n✅ Sequence Complete.\n", "success")
            
        except Exception as e:
            self.append_terminal(f"\n❌ Execution Error: {str(e)}\n", "error")

class SPITerminalFrame(UARTTerminalFrame):
    """SPI Terminal with Code Editor"""
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent, serial_conn, protocol_name="SPI")


class ProtocolsFrame(tk.Frame):
    """Protocols selection menu"""
    def __init__(self, parent, serial_conn=None, load_callback=None):
        super().__init__(parent)
        self.serial_conn = serial_conn
        self.load_callback = load_callback  # Callback to load protocol terminals
        self.configure(bg="#1e1e1e")
        
        self.setup_ui()
    
    def setup_ui(self):
        # Main container
        main_container = tk.Frame(self, bg="#1e1e1e")
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_container, 
                              text="Communication Protocols", 
                              font=("Segoe UI", 16, "bold"),
                              fg="white", 
                              bg="#1e1e1e")
        title_label.pack(pady=(0, 30))
        
        # Protocol tiles frame
        tiles_frame = tk.Frame(main_container, bg="#1e1e1e")
        tiles_frame.pack(fill="both", expand=True)
        
        # Define protocol items
        protocols = [
            ("UART", "📡", "#FF7D00", self.load_uart),
            ("I2C", "🔌", "#00BCD4", self.load_i2c),
            ("SPI", "⚡", "#2196F3", self.load_spi),
        ]
        
        # Configure grid
        num_cols = 3
        for i in range(num_cols):
            tiles_frame.grid_columnconfigure(i, weight=1, uniform="protocols")
        tiles_frame.grid_rowconfigure(0, weight=1)
        
        # Create protocol tiles
        for idx, (name, icon, color, command) in enumerate(protocols):
            tile = tk.Frame(tiles_frame, bg=color, bd=0, relief="flat", cursor="hand2")
            tile.grid(row=0, column=idx, padx=15, pady=15, sticky="nsew")
            
            # Make tile interactive
            def make_command(cmd):
                return lambda e: cmd()
            
            tile.bind("<Button-1>", make_command(command))
            tile.bind("<Enter>", lambda e, t=tile: t.config(bg=self.lighten_color(color)))
            tile.bind("<Leave>", lambda e, t=tile, c=color: t.config(bg=c))
            
            # Icon
            icon_label = tk.Label(tile, text=icon, font=("Segoe UI", 32), bg=color, fg="white")
            icon_label.pack(pady=(30, 10))
            icon_label.bind("<Button-1>", make_command(command))
            
            # Name
            name_label = tk.Label(tile, text=name, font=("Segoe UI", 14, "bold"), bg=color, fg="white")
            name_label.pack(pady=(0, 30))
            name_label.bind("<Button-1>", make_command(command))
    
    def lighten_color(self, color):
        """Lighten a hex color for hover effect"""
        # Simple lightening - convert hex to RGB, lighten, convert back
        color = color.lstrip('#')
        rgb = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        rgb = tuple(min(255, int(c * 1.2)) for c in rgb)
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
    
    def load_uart(self):
        """Load UART terminal"""
        if self.load_callback:
            self.load_callback('uart')
    
    def load_i2c(self):
        """Load I2C terminal"""
        if self.load_callback:
            self.load_callback('i2c')
    
    def load_spi(self):
        """Load SPI terminal"""
        if self.load_callback:
            self.load_callback('spi')


class TerminalFrame(tk.Frame):
    def __init__(self, parent, serial_conn=None):
        super().__init__(parent)
        self.serial_conn = serial_conn
        self.configure(bg="#1e1e1e")
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container
        main_container = tk.Frame(self, bg="#1e1e1e")
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_container, 
                              text="Terminal & Hex Dumper", 
                              font=("Segoe UI", 16, "bold"),
                              fg="white", 
                              bg="#1e1e1e")
        title_label.pack(pady=(0, 20))
        
        # Create two main sections
        # Left side - Terminal
        left_frame = tk.Frame(main_container, bg="#1e1e1e")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Right side - Hex output and controls
        right_frame = tk.Frame(main_container, bg="#1e1e1e")
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        # === LEFT SIDE - Terminal ===
        terminal_label = tk.Label(left_frame, 
                                 text="Code Terminal", 
                                 font=("Segoe UI", 12, "bold"),
                                 fg="white", 
                                 bg="#1e1e1e")
        terminal_label.pack(anchor="w", pady=(0, 10))
        
        # Terminal text area with scrollbar
        terminal_frame = tk.Frame(left_frame, bg="#2d2d2d", relief="solid", bd=1)
        terminal_frame.pack(fill="both", expand=True)
        
        self.terminal_text = scrolledtext.ScrolledText(
            terminal_frame,
            font=("Consolas", 10),
            bg="#0c0c0c",
            fg="#00ff00",
            insertbackground="#00ff00",
            selectbackground="#333333",
            wrap="word",
            height=20
        )
        self.terminal_text.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Add some placeholder text
        placeholder_code = """// Enter your code here
// Example Arduino code:

void setup() {
  Serial.begin(9600);
  pinMode(13, OUTPUT);
}

void loop() {
  digitalWrite(13, HIGH);
  delay(1000);
  digitalWrite(13, LOW);
  delay(1000);
}"""
        self.terminal_text.insert("1.0", placeholder_code)
        
        # Terminal buttons
        terminal_buttons_frame = tk.Frame(left_frame, bg="#1e1e1e")
        terminal_buttons_frame.pack(fill="x", pady=(10, 0))
        
        clear_btn = tk.Button(terminal_buttons_frame,
                             text="Clear Terminal",
                             font=("Segoe UI", 10),
                             bg="#dc3545",
                             fg="white",
                             relief="flat",
                             padx=15,
                             pady=5,
                             command=self.clear_terminal)
        clear_btn.pack(side="left", padx=(0, 10))
        
        load_btn = tk.Button(terminal_buttons_frame,
                            text="Load File",
                            font=("Segoe UI", 10),
                            bg="#6c757d",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.load_file)
        load_btn.pack(side="left", padx=(0, 10))

        save_btn = tk.Button(terminal_buttons_frame,
                            text="Save File",
                            font=("Segoe UI", 10),
                            bg="#28a745",
                            fg="white",
                            relief="flat",
                            padx=15,
                            pady=5,
                            command=self.save_file)
        save_btn.pack(side="left")
        
        # === RIGHT SIDE - Hex Output ===
        hex_label = tk.Label(right_frame, 
                            text="Hex Output", 
                            font=("Segoe UI", 12, "bold"),
                            fg="white", 
                            bg="#1e1e1e")
        hex_label.pack(anchor="w", pady=(0, 10))
        
        # Hex output area
        hex_frame = tk.Frame(right_frame, bg="#2d2d2d", relief="solid", bd=1)
        hex_frame.pack(fill="both", expand=True)
        
        self.hex_text = scrolledtext.ScrolledText(
            hex_frame,
            font=("Consolas", 9),
            bg="#1a1a1a",
            fg="#ffa500",
            state="disabled",
            wrap="word",
            height=15
        )
        self.hex_text.pack(fill="both", expand=True, padx=2, pady=2)
        
        # Control buttons
        control_frame = tk.Frame(right_frame, bg="#1e1e1e")
        control_frame.pack(fill="x", pady=(10, 0))
        
        # Main dump button
        self.dump_btn = tk.Button(control_frame,
                                 text="🔄 Generate Hex & Dump",
                                 font=("Segoe UI", 11, "bold"),
                                 bg="#28a745",
                                 fg="white",
                                 relief="flat",
                                 padx=20,
                                 pady=8,
                                 command=self.dump_to_hex)
        self.dump_btn.pack(fill="x", pady=(0, 10))
        
        # Additional controls
        controls_row = tk.Frame(control_frame, bg="#1e1e1e")
        controls_row.pack(fill="x")
        
        save_hex_btn = tk.Button(controls_row,
                                text="Save Hex",
                                font=("Segoe UI", 10),
                                bg="#0d6efd",
                                fg="white",
                                relief="flat",
                                padx=15,
                                pady=5,
                                command=self.save_hex_file)
        save_hex_btn.pack(side="left", padx=(0, 10))
        
        clear_hex_btn = tk.Button(controls_row,
                                 text="Clear Hex",
                                 font=("Segoe UI", 10),
                                 bg="#6c757d",
                                 fg="white",
                                 relief="flat",
                                 padx=15,
                                 pady=5,
                                 command=self.clear_hex)
        clear_hex_btn.pack(side="left")
        
        # Status label
        self.status_label = tk.Label(right_frame,
                                    text="Ready to generate hex file",
                                    font=("Segoe UI", 9),
                                    fg="#6c757d",
                                    bg="#1e1e1e")
        self.status_label.pack(pady=(10, 0))
        
    def clear_terminal(self):
        self.terminal_text.delete("1.0", tk.END)
        
    def load_file(self):
        file_path = filedialog.askopenfilename(
            title="Load Code File",
            filetypes=[
                ("C/C++ files", "*.c *.cpp *.h *.hpp"),
                ("Arduino files", "*.ino"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    self.terminal_text.delete("1.0", tk.END)
                    self.terminal_text.insert("1.0", content)
                    self.status_label.config(text=f"Loaded: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file:\n{str(e)}")

    def save_file(self):
        file_path = filedialog.asksaveasfilename(
            title="Save Code File",
            defaultextension=".c",
            filetypes=[
                ("C/C++ files", "*.c *.cpp *.h *.hpp"),
                ("Arduino files", "*.ino"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                content = self.terminal_text.get("1.0", tk.END)
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(content)
                self.status_label.config(text=f"Saved: {os.path.basename(file_path)}")
                messagebox.showinfo("Success", f"File saved successfully!\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")
                
    def clear_hex(self):
        self.hex_text.config(state="normal")
        self.hex_text.delete("1.0", tk.END)
        self.hex_text.config(state="disabled")
        
    def dump_to_hex(self):
        # Get code from terminal
        code = self.terminal_text.get("1.0", tk.END).strip()
        
        if not code:
            messagebox.showwarning("Warning", "Terminal is empty! Please enter some code first.")
            return
            
        try:
            # Update status
            self.status_label.config(text="Generating hex data...")
            self.update()
            
            # Simulate hex conversion (in reality, this would involve compilation)
            hex_data = self.convert_to_hex(code)
            
            # Display in hex output area
            self.hex_text.config(state="normal")
            self.hex_text.delete("1.0", tk.END)
            self.hex_text.insert("1.0", hex_data)
            self.hex_text.config(state="disabled")
            
            # Create hex file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"code_dump_{timestamp}.hex"
            
            # Save to file
            with open(filename, 'w') as hex_file:
                hex_file.write(hex_data)
            
            self.status_label.config(text=f"✅ Hex file created: {filename}")
            
            # Show success message
            messagebox.showinfo("Success", 
                              f"Code has been converted to hex format!\n\n"
                              f"File saved as: {filename}\n"
                              f"Location: {os.path.abspath(filename)}")
            
        except Exception as e:
            self.status_label.config(text="❌ Error generating hex file")
            messagebox.showerror("Error", f"Failed to create hex file:\n{str(e)}")
    
    def convert_to_hex(self, code):
        """
        Convert code to Intel HEX format (simplified simulation)
        In a real implementation, this would involve actual compilation
        """
        lines = code.split('\n')
        hex_output = []
        
        # Intel HEX header
        hex_output.append(":020000040000FA")  # Extended Linear Address Record
        
        address = 0x0000
        
        for line_num, line in enumerate(lines):
            if line.strip():  # Skip empty lines
                # Convert line to bytes
                line_bytes = line.encode('utf-8')
                
                # Split into 16-byte chunks (typical for Intel HEX)
                for i in range(0, len(line_bytes), 16):
                    chunk = line_bytes[i:i+16]
                    data_count = len(chunk)
                    
                    # Create hex record
                    record = f":{data_count:02X}{address:04X}00"
                    
                    # Add data bytes
                    for byte in chunk:
                        record += f"{byte:02X}"
                    
                    # Calculate checksum
                    checksum = 0
                    for j in range(1, len(record), 2):
                        checksum += int(record[j:j+2], 16)
                    checksum = (256 - (checksum & 0xFF)) & 0xFF
                    
                    record += f"{checksum:02X}"
                    hex_output.append(record)
                    
                    address += data_count
        
        # End of file record
        hex_output.append(":00000001FF")
        
        # Add header comment
        header = f"; Generated from EasyDAQ Terminal\n; Timestamp: {datetime.now()}\n; Total lines: {len(lines)}\n;\n"
        
        return header + '\n'.join(hex_output)
    
    def save_hex_file(self):
        hex_content = self.hex_text.get("1.0", tk.END).strip()
        
        if not hex_content:
            messagebox.showwarning("Warning", "No hex data to save!")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Save Hex File",
            defaultextension=".hex",
            filetypes=[
                ("Intel HEX files", "*.hex"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as file:
                    file.write(hex_content)
                self.status_label.config(text=f"✅ Saved: {os.path.basename(file_path)}")
                messagebox.showinfo("Success", f"Hex file saved successfully!\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")

class EasyDAQApp:
    def __init__(self, root):
        self.root = root
        self.root.title("EasyDAQ")
        # self.root.state("zoomed")  # Make window maximized (big size)
        self.root.geometry("850x680")
        self.root.configure(bg="#1e1e1e")
        self.ser = None
        self.relay_states = {}
        self.current_frame = None
        self.previous_ports = set()  # Track previous ports for auto-detection
        # frame = PT100GUI(self.root, self.ser)

        # Define colors for tiles
        self.tile_colors = [
            "#FF7D00",  # Orange
            "#00BCD4",  # Teal
            "#2196F3",  # Blue
            "#673AB7",  # Purple
            "#4CAF50",  # Green
            "#F44336",  # Red
            "#009688",  # Dark Teal
            "#9C27B0",  # Violet
            "#3F51B5",  # Indigo
        ]
        
        # Get base path for assets (works in both dev and PyInstaller executable)
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            if hasattr(sys, '_MEIPASS'):
                self.base_path = sys._MEIPASS
            else:
                self.base_path = os.path.dirname(sys.executable)
        else:
            # Running as script
            self.base_path = os.path.dirname(os.path.abspath(__file__))
       
        self.setup_connection_ui()
    
    def get_asset_path(self, asset_name):
        """Get the correct path to an asset file (works in dev and executable)"""
        return os.path.join(self.base_path, "assets", asset_name)
        self.monitor_serial_connection()
   

    # Video background method removed


    def setup_connection_ui(self):
        self.connection_frame = tk.Frame(self.root)
        self.connection_frame.pack(fill="both", expand=True)

        # === Load Original Background Image (once) ===
        try:
            bg_image_path = self.get_asset_path("images.jpg")
            self.original_bg_image = Image.open(bg_image_path)
            self.bg_photo = ImageTk.PhotoImage(self.original_bg_image)
            self.bg_label = tk.Label(self.connection_frame, image=self.bg_photo)
            self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            self.bg_label.lower()  # Put background behind other widgets
            self.root.bind("<Configure>", self.resize_background)  # Bind resize event
        except Exception as e:
            # Fallback: set a solid color background if image fails to load
            self.connection_frame.configure(bg="#f0f0f0")
            # Keep reference to prevent garbage collection even if image fails
            self.original_bg_image = None
            self.bg_photo = None

        # === Styling ===
        style = ttk.Style()
        style.configure("TLabel", font=("Segoe UI", 11), background="#ffffff")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6)
        style.configure("TCombobox", padding=5)

        # === Overlay ===
        overlay = tk.Frame(self.connection_frame, bg="#ffffff", bd=2, relief="ridge")
        overlay.place(relx=0.5, rely=0.5, anchor="center", width=420, height=420)
        # === Header with Main Title and Company Name ===
        header_frame = tk.Frame(overlay, bg="#ffffff")
        header_frame.pack(pady=(15, 10))
        
        # Main title
        # Company logo (on top of the header)
        try:
            logo_img = Image.open("assets/company_logo.png")  # Update path as needed
            logo_img = logo_img.resize((100, 40), Image.Resampling.LANCZOS)
            self.logo_photo_conn = ImageTk.PhotoImage(logo_img)
            logo_label = tk.Label(header_frame, image=self.logo_photo_conn, bg="#ffffff")
            logo_label.pack(pady=(0, 5))
        except Exception as e:
            print(f"Logo load error: {e}")

        ttk.Label(header_frame, text="EasyDAQ", font=("Segoe UI", 14, "bold")).pack()
        
        # Company name - light and faded
        company_label = tk.Label(header_frame, text="Techfluent Solutions Pvt Ltd", 
                                font=("Segoe UI", 9), 
                                fg="#888888", 
                                bg="#ffffff")
        company_label.pack(pady=(2, 0))
        # === Port Section ===
        ttk.Label(overlay, text="Port:").pack(anchor="w", padx=20, pady=(15, 5))
        self.port_combobox = ttk.Combobox(overlay, width=28, state="readonly")
        self.port_combobox.pack(pady=5)

        self.refresh_button = ttk.Button(overlay, text="🔄 Refresh", command=self.refresh_ports)
        self.refresh_button.pack(pady=10)

        # === Baud Rate ===
        ttk.Label(overlay, text="Baud Rate:").pack(anchor="w", padx=20, pady=(15, 5))
        self.baud_combobox = ttk.Combobox(overlay, width=28, state="readonly")
        self.baud_combobox['values'] = ["9600", "19200", "38400", "57600", "115200"]
        self.baud_combobox.set("9600")  # Default value
        self.baud_combobox.pack(pady=5)


        # === Connect Button ===
        self.connect_button = ttk.Button(overlay, text="🔌 Connect", command=self.connect_serial)
        self.connect_button.pack(pady=20)
        self.status_label = tk.Label(self.root, text="Disconnected", fg="white", bg="red", font=("Segoe UI", 10, "bold"), anchor="w")
        self.status_label.pack(side="bottom", anchor="w", fill="x")
        self.refresh_ports()
        # Initialize previous_ports with current ports
        self.previous_ports = set(port.device for port in serial.tools.list_ports.comports())
        # Start monitoring for new ports
        self.monitor_ports()

    def resize_background(self, event):
        new_width = event.width
        new_height = event.height
        resized = self.original_bg_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self.bg_photo = ImageTk.PhotoImage(resized)
        self.bg_label.configure(image=self.bg_photo)

    def update_status(self, status):
        if status == "connected":
            self.status_label.config(text="Connected", bg="green", fg="white")
        else:
            self.status_label.config(text="Disconnected", bg="red", fg="white")
   
    def monitor_serial_connection(self):
        try:
            # ✅ Use cached port and baud instead of destroyed widgets
            selected_port = getattr(self, "selected_port", None)
            baud = getattr(self, "selected_baud", 9600)

            available_ports = [port.device for port in serial.tools.list_ports.comports()]

            if self.ser:
                if not self.ser.is_open or selected_port not in available_ports:
                    self.ser.close()
                    self.ser = None
                    self.update_status("disconnected")
                else:
                    try:
                        self.ser.write(b'\n')
                        self.update_status("connected")
                    except (serial.SerialException, OSError):
                        self.ser.close()
                        self.ser = None
                        self.update_status("disconnected")
            else:
                if selected_port and selected_port in available_ports:
                    try:
                        self.ser = serial.Serial(selected_port, baud, timeout=1)
                        time.sleep(2)
                        self.update_status("connected")
                        print("Auto-reconnected to", selected_port)
                    except Exception as e:
                        print("Reconnection failed:", e)
                        self.ser = None
                        self.update_status("disconnected")
                else:
                    self.update_status("disconnected")

        except Exception as e:
            print("Unexpected error in monitor:", e)
            self.update_status("disconnected")
            self.ser = None

        # ✅ Schedule the next monitor check
        self.monitor_job_id = self.root.after(1000, self.monitor_serial_connection)

    #available ports visible
    # def refresh_ports(self):
    #     ports = serial.tools.list_ports.comports()
    #     port_list = [port.device for port in ports]

    #     # Show ports in the label
    #     if port_list:
    #         ports_text = "\n".join(port_list)
    #         self.port_entry.delete(0, tk.END)
    #         self.port_entry.insert(0, port_list[0])  # Auto-fill first available port
    #     else:
    #         ports_text = "No ports found."
    #         self.port_entry.delete(0, tk.END)

    #     self.available_ports_label.config(text=f"Available Ports:\n{ports_text}")

    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        port_list = [port.device for port in ports]

        if hasattr(self, 'port_combobox'):
            # Update combobox values with available ports
            self.port_combobox['values'] = port_list
            
            if port_list:
                # Auto-select first available port if nothing is selected
                if not self.port_combobox.get():
                    self.port_combobox.set(port_list[0])
            else:
                # Clear selection if no ports found
                self.port_combobox.set("")
    
    def monitor_ports(self):
        """Monitor for new ports and auto-fill when a board is connected"""
        try:
            # Only monitor if we're still on the connection screen (connection_frame exists)
            if not hasattr(self, 'connection_frame') or not self.connection_frame.winfo_exists():
                return
            
            current_ports = set(port.device for port in serial.tools.list_ports.comports())
            
            # Check if a new port appeared (board connected)
            new_ports = current_ports - self.previous_ports
            
            if new_ports and hasattr(self, 'port_combobox'):
                # New port detected - update combobox and auto-select it
                port_list = sorted([port.device for port in serial.tools.list_ports.comports()])
                self.port_combobox['values'] = port_list
                new_port = sorted(new_ports)[0]  # Get the first new port
                self.port_combobox.set(new_port)
                print(f"Auto-detected new port: {new_port}")
            elif current_ports != self.previous_ports:
                # Ports changed (added or removed) - update combobox values
                port_list = sorted([port.device for port in serial.tools.list_ports.comports()])
                current_selection = self.port_combobox.get()
                self.port_combobox['values'] = port_list
                # Restore selection if it still exists, otherwise select first port
                if current_selection in port_list:
                    self.port_combobox.set(current_selection)
                elif port_list:
                    self.port_combobox.set(port_list[0])
            
            # Update previous ports list
            self.previous_ports = current_ports
            
            # Schedule next check (every 500ms for responsive detection)
            if hasattr(self, 'connection_frame') and self.connection_frame.winfo_exists():
                self.root.after(500, self.monitor_ports)
        except Exception as e:
            print(f"Error monitoring ports: {e}")
            # Continue monitoring even if there's an error
            if hasattr(self, 'connection_frame') and self.connection_frame.winfo_exists():
                self.root.after(500, self.monitor_ports)


    def get_port_manufacturer(self, port_name):
        """Get the manufacturer of a serial port"""
        try:
            ports = serial.tools.list_ports.comports()
            for port in ports:
                if port.device == port_name:
                    return port.manufacturer
        except Exception as e:
            print(f"Error getting manufacturer: {e}")
        return None

    def connect_serial(self):
        port = self.port_combobox.get()

        if not port:
            messagebox.showerror("No Port Selected", "Please select a port from the dropdown.")
            return

        baud = int(self.baud_combobox.get())


        try:
            self.ser = serial.Serial(port, baud, timeout=1)
            time.sleep(2)  # Allow time for device reset if needed

            # ✅ Cache these so we can keep monitoring after destroying widgets
            self.selected_port = port
            self.selected_baud = baud

            self.update_status("connected")
            
            # Check manufacturer
            manufacturer = self.get_port_manufacturer(port)
            print(f"Detected manufacturer: {manufacturer}")
            
            # ✅ Show success dialog
            messagebox.showinfo("Connection Successful", f"Connected to {port} at {baud} baud.")
            
            # Check if manufacturer is Silicon Labs (case-insensitive)
            is_silicon_labs = manufacturer and "silicon labs" in manufacturer.lower()
            
            if is_silicon_labs:
                # Silicon Labs board - show GUI
                print("Silicon Labs board detected - opening GUI")
                self.show_main_ui()
            else:
                # Non-Silicon Labs board - show terminal
                print(f"Non-Silicon Labs board detected (manufacturer: {manufacturer}) - opening terminal")
                self.show_terminal_mode()

        except Exception as e:
            print("Connection failed:", e)
            self.update_status("disconnected")
            
            # ✅ Show error dialog
            messagebox.showerror("Connection Failed", f"Failed to connect to {port}.\n\nError: {e}")



    def show_main_ui(self):
        self.root.unbind("<Configure>")  # Unbind background resize event
        self.connection_frame.destroy()

        # Create main content frame
        self.main_frame = tk.Frame(self.root, bg="#1e1e1e")
        self.main_frame.pack(fill="both", expand=True)
       
        # Create header with title
        header_frame = tk.Frame(self.main_frame, bg="#2d2d2d", height=60)
        header_frame.pack(fill="x")
        
        # Create a frame for the title and company name
        title_frame = tk.Frame(header_frame, bg="#2d2d2d")
        title_frame.pack(side="left", padx=20, pady=10)
        
        # Company logo (left of the title)
        try:
            logo_img = Image.open("assets/company_logo.png")  # Update path as needed
            logo_img = logo_img.resize((100, 40), Image.Resampling.LANCZOS)
            self.logo_photo = ImageTk.PhotoImage(logo_img)
            logo_label = tk.Label(title_frame, image=self.logo_photo, bg="#2d2d2d")
            logo_label.pack(side="left", padx=(0, 10))
        except Exception as e:
            print(f"Logo load error: {e}")

        # Main title
        header_label = tk.Label(title_frame, text="EasyDAQ", font=("Segoe UI", 10, "bold"),
                       bg="#2d2d2d", fg="white")
        header_label.pack(anchor="w")
        
        # Company name - light and faded
        company_label = tk.Label(title_frame, text="Techfluent Solutions Pvt Ltd", 
                    font=("Segoe UI", 8), 
                    fg="#666666", 
                    bg="#2d2d2d")
        company_label.pack(anchor="w")
       
        # Create back button (hidden initially - will show when module is loaded)
        self.back_button = tk.Button(
        header_frame,
        text="🏠 Home",
        bg="#0d6efd",             # Bootstrap Primary Blue
        fg="white",
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        activebackground="#0b5ed7",
        activeforeground="white",
        padx=16,
        pady=6,
        bd=0,
        command=self.show_tiles_menu
    )

        self.back_button.pack(side="right", padx=20, pady=10)
        self.back_button.pack_forget()  # Hide initially
       
        # Create a frame for the tiles
        self.tiles_frame = tk.Frame(self.main_frame, bg="#1e1e1e")
        self.tiles_frame.pack(fill="both", expand=True, padx=20, pady=20)
       # Battery percentage label on the right side of header
        self.battery_label = tk.Label(header_frame, text="🔋Battery: 100%", font=("Segoe UI", 10),
                                    bg="#2d2d2d", fg="white")
        self.battery_label.pack(side="right", padx=20, pady=15)

        # Start battery update loop
        self.update_battery_percentage()

        # Create the tile-based menu
        self.show_tiles_menu()
       
    def show_tiles_menu(self):
        # Hide back button when showing main menu
        self.back_button.pack_forget()
       
        # Clear any current content
        if self.current_frame:
            self.current_frame.destroy()
            self.current_frame = None
           
        # Show tiles frame
        self.tiles_frame.pack(fill="both", expand=True, padx=20, pady=20)
       
        # Define menu items with their icons (emoji as placeholders)
        menu_items = [
            ("Digital I/O", "💡", self.display_output),
            # ("Max Sensor", "🖲️", self.load_max30102),
            ("GPIO's", "◁ ▷", self.load_gpio),
            ("Multimeter", "📟", self.load_multimeter_module),
            ("Waveform", "～⎍", self.load_pwm_signal),
            ("Oscilloscope", "📈", self.Oscilloscope),
            ("SD Card", "💾", self.load_sd_card_rw),
            ("Power Supply", "– +", self.load_power_supply_control),
            ("Logic Analyzer", "🔍", self.load_logic_analyzer),
            ("PT100", "🌡️", self.load_pt100),
            ("Protocols", "📡", self.load_protocols),  # Protocols tile

        ]
       
        # Calculate grid layout
        num_cols = 3
        num_rows = (len(menu_items) + num_cols - 1) // num_cols  # Ceiling division
       
        # Configure grid
        for i in range(num_rows):
            self.tiles_frame.grid_rowconfigure(i, weight=1)
        for i in range(num_cols):
            self.tiles_frame.grid_columnconfigure(i, weight=1)
       
        # Create tiles
        for idx, (text, icon, command) in enumerate(menu_items):
            row = idx // num_cols
            col = idx % num_cols
           
            # Determine size based on importance
            # Make some tiles larger (2x1 or 1x2)
            width = 1
            height = 1
           
            # Random color from our tile_colors list
            color = self.tile_colors[idx % len(self.tile_colors)]
           
            # Create tile frame
            tile = tk.Frame(self.tiles_frame, bg=color, bd=0, relief="flat")
            tile.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
           
            # Create content inside tile
            icon_label = tk.Label(tile, text=icon, font=("Segoe UI", 24), bg=color, fg="white")
            icon_label.pack(pady=(20, 5))
           
            text_label = tk.Label(tile, text=text, font=("Segoe UI", 11), bg=color, fg="white")
            text_label.pack(pady=(0, 20))
           
            # Make the whole tile clickable
            tile.bind("<Button-1>", lambda e, cmd=command: cmd())
            icon_label.bind("<Button-1>", lambda e, cmd=command: cmd())
            text_label.bind("<Button-1>", lambda e, cmd=command: cmd())
   
    def update_battery_percentage(self):
        # Simulated battery level for demonstration
        battery_level = 80  # Replace this with actual battery read

        # Choose color and icon based on level
        if battery_level >= 80:
            color = "green"
            icon = "🔋"
        # elif battery_level >= 50:
        #     color = "orange"
        #     icon = "🔋"
        # else:
        #     color = "red"
        #     icon = "🪫"  # Optional: use low battery icon

        # Update label
        self.battery_label.config(
            text=f"{icon} Battery: {battery_level}%",
            fg=color
        )

        # Schedule next update in 10 seconds
        self.root.after(10000, self.update_battery_percentage)
 
    # def update_battery_percentage(self):
    #     # TODO: Replace this with actual battery reading logic
    #     # For demo, we simulate battery level dropping from 100% to 0% every minute:
    #     import random
    #     battery_level = random.randint(20, 100)  # simulate random battery for demo
        
    #     self.battery_label.config(text=f"🔋Battery: {battery_level}%")
        
    #     # Schedule next update in 10 seconds (10000 ms)
    #     self.root.after(10000, self.update_battery_percentage)
    # def update_battery_percentage(self):
    #     import random
    #     battery_level = random.randint(20, 100)  # Simulated battery level

    #     # Set color based on level
    #     if battery_level <= 20:
    #         color = "red"
    #     elif battery_level <= 40:
    #         color = "orange"
    #     else:
    #         color = "green"

    #     self.battery_label.config(
    #         text=f"🔋Battery: {battery_level}%",
    #         fg=color  # Change text color based on level
    #     )

    #     # Schedule next update in 20 seconds
    #     self.root.after(20000, self.update_battery_percentage)

           
    def load_module(self, module_frame):
        # Hide the tiles menu
        self.tiles_frame.pack_forget()
       
        # Show back button
        self.back_button.pack(side="right", padx=20, pady=10)
       
        # Show the selected module
        self.current_frame = module_frame
        self.current_frame.pack(fill="both", expand=True)

    def display_output(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = DigitalIOFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_max30102(self):
        try:
            import importlib
            import max30102_sensor
            importlib.reload(max30102_sensor)
            
            if self.current_frame:
                self.current_frame.destroy()
            new_frame = max30102_sensor.MAX30102Frame(self.main_frame, serial_conn=self.ser)
            self.load_module(new_frame)
        except Exception as e:
            messagebox.showerror("Error Loading Module", f"Failed to reload MAX30102 module:\n{e}")

    def load_gpio(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = GPIO(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_multimeter_module(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = MultimeterFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_voltage_measurement(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = VoltageMeasurementFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_resistance_measurement(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = ResistanceMeasurementFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_capacitance_measurement(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = CapacitanceMeasurementFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_pwm_signal(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = PWMSignalFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def Oscilloscope(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = Oscilloscope(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_sd_card_rw(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = SDCardRWFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_power_supply_control(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = PowerSupplyController(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)
    
    def load_logic_analyzer(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = LogicAnalyzer(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_pt100(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = PT100GUI(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)

    def load_terminal(self):
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = TerminalFrame(self.main_frame, serial_conn=self.ser)
        self.load_module(new_frame)
    
    def load_protocols(self):
        """Load protocols selection menu"""
        if self.current_frame:
            self.current_frame.destroy()
        new_frame = ProtocolsFrame(self.main_frame, serial_conn=self.ser, load_callback=self.load_protocol_terminal)
        self.load_module(new_frame)
    
    def load_protocol_terminal(self, protocol_type):
        """Load specific protocol terminal based on type"""
        if self.current_frame:
            self.current_frame.destroy()
        
        if protocol_type == 'uart':
            new_frame = UARTTerminalFrame(self.main_frame, serial_conn=self.ser)
            self.load_module(new_frame)
        elif protocol_type == 'i2c':
            new_frame = I2CTerminalFrame(self.main_frame, serial_conn=self.ser)
            self.load_module(new_frame)
        elif protocol_type == 'spi':
            new_frame = SPITerminalFrame(self.main_frame, serial_conn=self.ser)
            self.load_module(new_frame)
    


    def show_terminal_mode(self):
        """Show terminal interface for non-Silicon Labs boards"""
        self.root.unbind("<Configure>")  # Unbind background resize event
        self.connection_frame.destroy()

        # Create main content frame
        self.main_frame = tk.Frame(self.root, bg="#1e1e1e")
        self.main_frame.pack(fill="both", expand=True)
       
        # Create header with title
        header_frame = tk.Frame(self.main_frame, bg="#2d2d2d", height=60)
        header_frame.pack(fill="x")
        
        # Create a frame for the title and company name
        title_frame = tk.Frame(header_frame, bg="#2d2d2d")
        title_frame.pack(side="left", padx=20, pady=10)
        
        # Company logo (left of the title)
        try:
            logo_img = Image.open("assets/company_logo.png")
            logo_img = logo_img.resize((100, 40), Image.Resampling.LANCZOS)
            self.logo_photo = ImageTk.PhotoImage(logo_img)
            logo_label = tk.Label(title_frame, image=self.logo_photo, bg="#2d2d2d")
            logo_label.pack(side="left", padx=(0, 10))
        except Exception as e:
            print(f"Logo load error: {e}")

        # Main title
        header_label = tk.Label(title_frame, text="EasyDAQ - Terminal Mode", font=("Segoe UI", 10, "bold"),
                       bg="#2d2d2d", fg="white")
        header_label.pack(anchor="w")
        
        # Company name - light and faded
        company_label = tk.Label(title_frame, text="Techfluent Solutions Pvt Ltd", 
                    font=("Segoe UI", 8), 
                    fg="#666666", 
                    bg="#2d2d2d")
        company_label.pack(anchor="w")

        # Show terminal frame
        terminal_frame = TerminalFrame(self.main_frame, serial_conn=self.ser)
        terminal_frame.pack(fill="both", expand=True, padx=20, pady=20)


if __name__ == "__main__":
    # Show installer GUI first (like Windows installer)
    # try:
    #     import installer_gui
    #     # Create installer window
    #     installer_root = tk.Tk()
    #     installer_app = installer_gui.WindowsInstallerGUI(installer_root)
        
    #     # Run installer GUI - it will close itself when done
    #     installer_root.mainloop()
        
    #     # After installer closes, launch the main application
    #     root = tk.Tk()
    #     app = EasyDAQApp(root)
    #     root.mainloop()
    # except Exception as e:
    #     # If installer GUI fails, fall back to direct launch
    #     # Check if this is first run and run installer if needed
    #     install_flag = os.path.join(os.path.expanduser("~"), ".easydaq_installed")
    #     if not os.path.exists(install_flag):
    #         try:
    #             # Try to import and run installer
    #             import installer_script
    #             # Run installer - it will install MinGW and set up environment
    #             installer_script.main()
    #         except Exception:
    #             pass
        
        # Launch the application
        root = tk.Tk()
        app = EasyDAQApp(root)
        root.mainloop()