"""
MAX30102 Quick Test - Simple version
Copy this into I2C Terminal Code Editor and run
"""

import time

if 'i2c' not in globals() or i2c is None:
    print("❌ I2C interface not available. Run this in I2C Terminal.")
else:
    ADDR = 0x57  # MAX30102 I2C address
    
    print("MAX30102 Quick Test")
    print("-" * 40)
    
    # Enable I2C if needed
    if serial_conn and serial_conn.is_open:
        serial_conn.write(b"AI2CON7B\n")
        time.sleep(0.2)
    
    # Reset
    print("Resetting...")
    i2c.write(ADDR, 0x09, 0x40)
    time.sleep(0.5)
    
    # Configure
    print("Configuring...")
    i2c.write(ADDR, 0x0C, 0x24)  # Red LED
    i2c.write(ADDR, 0x0D, 0x24)  # IR LED
    i2c.write(ADDR, 0x0A, 0x27)  # SpO2 config
    i2c.write(ADDR, 0x09, 0x03)  # SpO2 mode
    i2c.write(ADDR, 0x02, 0xC0)  # Enable interrupts
    
    print("Ready! Reading sensor...")
    print("Place finger on sensor\n")
    
    try:
        for i in range(20):  # Read 20 samples
            wr = i2c.read(ADDR, 0x04)  # FIFO write pointer
            rd = i2c.read(ADDR, 0x06)  # FIFO read pointer
            
            if wr is not None and rd is not None:
                samples = (wr - rd) & 0x1F
                if samples > 0:
                    # Read one sample (6 bytes)
                    data = []
                    for j in range(6):
                        val = i2c.read(ADDR, 0x07)
                        if val is not None:
                            data.append(val)
                    
                    if len(data) >= 6:
                        red = (data[0] << 16) | (data[1] << 8) | data[2]
                        ir = (data[3] << 16) | (data[4] << 8) | data[5]
                        red &= 0x3FFFF
                        ir &= 0x3FFFF
                        
                        status = "✓" if ir > 50000 else "✗"
                        print(f"[{i+1:2d}] Red: {red:6d} | IR: {ir:6d} {status}")
            
            time.sleep(0.3)
        
        print("\nTest complete!")
        
    except Exception as e:
        print(f"Error: {e}")



