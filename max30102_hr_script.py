import serial
import time
import sys
from serial.tools import list_ports

def get_serial_port():
    """Auto-detect likely serial port"""
    ports = list(list_ports.comports())
    for p in ports:
        # Adjust signature as needed for your specific device
        if "Silicon Labs" in p.description or "USB Serial" in p.description:
            return p.device
    return ports[0].device if ports else None

def send_command(ser, cmd, delay=0.1):
    """Send a command and print response"""
    if not cmd.strip() or cmd.strip().startswith("#"):
        return

    # Handle local scripts delays
    if cmd.upper().startswith("WAIT"):
        try:
            val = float(cmd.split()[1])
            print(f"Waiting {val}s...")
            time.sleep(val)
        except:
            pass
        return

    if cmd.upper().startswith("PRINT"):
        print(f"[INFO] {cmd[6:].strip()}")
        return

    print(f"Sending: {cmd}")
    full_cmd = cmd + "\n"
    ser.write(full_cmd.encode())
    time.sleep(delay)
    
    # Read response
    while ser.in_waiting:
        try:
            line = ser.readline().decode().strip()
            if line:
                print(f"  < {line}")
        except:
            pass

def main():
    port = get_serial_port()
    if not port:
        print("No serial port found!")
        sys.exit(1)

    print(f"Connecting to {port}...")
    try:
        ser = serial.Serial(port, 115200, timeout=1)
        time.sleep(1) # Wait for reset
    except Exception as e:
        print(f"Error connecting: {e}")
        sys.exit(1)

    # MAX30102 Configuration Sequence
    commands = [
        "AI2CON7B",      # Enable I2C Interface on firmware
        "PRINT Initializing Heart Rate Sensor...",
        
        # 1. Reset
        "W 57 09 40",
        "WAIT 0.5",
        
        # 2. Interrupt Enable (A_FULL + PPG_RDY)
        "W 57 02 C0",
        "W 57 03 00",
        
        # 3. FIFO Setup (Avg 4, Rollover En)
        "W 57 08 4F",
        "W 57 04 00",    # FIFO Wr Ptr
        "W 57 05 00",    # Ovr Counter
        "W 57 06 00",    # FIFO Rd Ptr
        
        # 4. Mode Config (SpO2 Mode: Red + IR)
        "W 57 09 03",
        
        # 5. SpO2 Config (Range 4096, 100Hz)
        "W 57 0A 27",
        
        # 6. LED Pulse Amplitude (7mA approx)
        "W 57 0C 24",    # LED1 (Red)
        "W 57 0D 24",    # LED2 (IR)
        
        "PRINT Configuration Complete!",
        "PRINT Verifying Mode (Expect 0x03)...",
        "R 57 09",
        
        "PRINT Reading Status...",
        "R 57 00"
    ]

    try:
        for cmd in commands:
            send_command(ser, cmd)

        print("\nStarting continuous read loop (Press Ctrl+C to stop)...")
        print("Reading FIFO Data (Register 0x07)...")
        
        while True:
            # Continuously read FIFO data
            # Typically 6 bytes per sample (3 bytes Red, 3 bytes IR)
            # Adjust 'R' command if firmware supports reading multiple bytes
            # Otherwise we are just pinging the status or single byte here
            
            # Example: Read FIFO Data register
            send_command(ser, "R 57 07", delay=0.05)
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\nStopping...")
        ser.close()

if __name__ == "__main__":
    main()

