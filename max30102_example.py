"""
MAX30102 Example for EasyDAQ I2C Terminal
Copy and paste this code into the I2C Terminal's Code Editor tab, then click "Run Sequence"

This version works on Windows and uses serial commands instead of smbus.
"""

# Check if I2C interface is available
if 'i2c' not in globals() or i2c is None:
    print("Error: I2C interface not available.")
    print("Make sure you're running this in the I2C Terminal.")
else:
    # MAX30102 I2C Address
    MAX30102_ADDR = 0x57
    
    # Register Addresses
    REG_INTR_STATUS_1 = 0x00
    REG_INTR_STATUS_2 = 0x01
    REG_INTR_ENABLE_1 = 0x02
    REG_INTR_ENABLE_2 = 0x03
    REG_FIFO_WR_PTR = 0x04
    REG_FIFO_RD_PTR = 0x06
    REG_FIFO_DATA = 0x07
    REG_MODE_CONFIG = 0x09
    REG_SPO2_CONFIG = 0x0A
    REG_LED1_PA = 0x0C  # IR LED
    REG_LED2_PA = 0x0D  # Red LED
    
    print("Initializing MAX30102 sensor...")
    
    # 1. Reset
    print("Resetting sensor...")
    i2c.write(MAX30102_ADDR, REG_MODE_CONFIG, 0x40)
    time.sleep(0.5)
    
    # 2. Configure LED pulse amplitude
    print("Configuring LEDs...")
    i2c.write(MAX30102_ADDR, REG_LED1_PA, 0x24)  # IR LED
    i2c.write(MAX30102_ADDR, REG_LED2_PA, 0x24)  # Red LED
    
    # 3. Configure SpO2 mode
    print("Configuring SpO2 mode...")
    i2c.write(MAX30102_ADDR, REG_SPO2_CONFIG, 0x27)  # 100Hz, 411us pulse width
    
    # 4. Set mode to SpO2 (Red + IR)
    i2c.write(MAX30102_ADDR, REG_MODE_CONFIG, 0x03)
    
    # 5. Enable interrupts
    i2c.write(MAX30102_ADDR, REG_INTR_ENABLE_1, 0xC0)
    i2c.write(MAX30102_ADDR, REG_INTR_ENABLE_2, 0x00)
    
    print("Sensor configured!")
    print("\nReading sensor data (press Ctrl+C to stop)...\n")
    
    try:
        while True:
            # Read FIFO pointers
            wr_ptr = i2c.read(MAX30102_ADDR, REG_FIFO_WR_PTR)
            rd_ptr = i2c.read(MAX30102_ADDR, REG_FIFO_RD_PTR)
            
            if wr_ptr is not None and rd_ptr is not None:
                num_samples = (wr_ptr - rd_ptr) & 0x1F
                if num_samples > 0:
                    print(f"FIFO: {num_samples} samples available (WR: 0x{wr_ptr:02X}, RD: 0x{rd_ptr:02X})")
                else:
                    print("FIFO: No samples available")
            
            # Read status
            status1 = i2c.read(MAX30102_ADDR, REG_INTR_STATUS_1)
            status2 = i2c.read(MAX30102_ADDR, REG_INTR_STATUS_2)
            if status1 is not None:
                print(f"Status: 0x{status1:02X} 0x{status2:02X if status2 else 0:02X}")
            
            time.sleep(0.5)
            
    except KeyboardInterrupt:
        print("\nStopped reading sensor data.")

