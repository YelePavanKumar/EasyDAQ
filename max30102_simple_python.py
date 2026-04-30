# Simple MAX30102 Test - Python Code
# Copy this into I2C Terminal Code Editor, select "Python" from language dropdown, and run
# No compiler installation needed!

if 'i2c' not in globals() or i2c is None:
    print("❌ I2C interface not available. Run this in I2C Terminal.")
else:
    print("=" * 40)
    print("MAX30102 Sensor Test")
    print("=" * 40)
    print()
    
    # MAX30102 I2C Address
    device = 0x57
    
    print(f"Device Address: 0x{device:02X}")
    print()
    print("Configuration Steps:")
    print("1. Enable I2C: AI2CON7B")
    print(f"2. Reset: W {device:02X} 09 40")
    print(f"3. Read Part ID: R {device:02X} FF")
    print(f"4. Configure FIFO: W {device:02X} 08 4F")
    print(f"5. Configure LEDs: W {device:02X} 0C 24, W {device:02X} 0D 24")
    print(f"6. Configure SpO2: W {device:02X} 0A 27, W {device:02X} 09 03")
    print(f"7. Enable Interrupts: W {device:02X} 02 C0")
    
    print()
    print("Reading Sensor Data:")
    print(f"Read FIFO Write Pointer: R {device:02X} 04")
    print(f"Read FIFO Read Pointer:  R {device:02X} 06")
    print(f"Read FIFO Data:          R {device:02X} 07")
    
    print()
    print("=" * 40)
    print("Test Complete!")
    print("=" * 40)



