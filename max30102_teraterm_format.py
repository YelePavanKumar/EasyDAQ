"""
MAX30102 Test Script - Matching Tera Term Format
This script uses the exact same command format as Tera Term:
- R <device> <register> for read
- W <device> <register> <data> for write
- AI2CON7B to enable I2C

Copy this into I2C Terminal Code Editor and run
"""

import time

# Check if I2C interface is available
if 'i2c' not in globals() or i2c is None:
    print("❌ Error: I2C interface not available.")
    print("   Make sure you're running this in the I2C Terminal.")
else:
    # MAX30102 I2C Address (0x57 in hex = 87 in decimal, but we use hex format)
    MAX30102_ADDR = 0x57
    
    print("=" * 60)
    print("MAX30102 Sensor Test (Tera Term Format)")
    print("=" * 60)
    
    # Step 1: Enable I2C Interface (same as Tera Term)
    print("\n[1] Enabling I2C Interface (AI2CON7B)...")
    if serial_conn and serial_conn.is_open:
        try:
            serial_conn.write(b"AI2CON7B\n")
            time.sleep(0.3)
            print("   ✓ I2C Interface enabled")
        except Exception as e:
            print(f"   ⚠ Warning: {e}")
    else:
        print("   ❌ Serial connection not available")
    
    # Step 2: Read Part ID (Register 0xFF) - Same as Tera Term: R 57 FF
    print("\n[2] Reading Part ID (R 57 FF)...")
    try:
        time.sleep(0.1)
        part_id = i2c.read(MAX30102_ADDR, 0xFF)
        if part_id is not None:
            print(f"   Read: Device 0x{MAX30102_ADDR:02X} Reg 0xFF = 0x{part_id:02X}")
            if part_id == 0x15:
                print("   ✓ MAX30102 detected (Part ID = 0x15)")
            else:
                print(f"   ⚠ Unexpected Part ID: 0x{part_id:02X} (Expected 0x15)")
        else:
            print("   ❌ Could not read Part ID")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 3: Software Reset (W 57 09 40)
    print("\n[3] Software Reset (W 57 09 40)...")
    try:
        i2c.write(MAX30102_ADDR, 0x09, 0x40)
        time.sleep(0.5)
        print("   ✓ Reset command sent")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 4: Configure FIFO (W 57 08 4F)
    print("\n[4] Configuring FIFO (W 57 08 4F)...")
    try:
        i2c.write(MAX30102_ADDR, 0x08, 0x4F)  # FIFO Config
        time.sleep(0.1)
        i2c.write(MAX30102_ADDR, 0x04, 0x00)  # FIFO Write Pointer
        i2c.write(MAX30102_ADDR, 0x05, 0x00)  # FIFO Overflow Counter
        i2c.write(MAX30102_ADDR, 0x06, 0x00)  # FIFO Read Pointer
        print("   ✓ FIFO configured")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 5: Configure LEDs (W 57 0C 24 and W 57 0D 24)
    print("\n[5] Configuring LEDs...")
    try:
        i2c.write(MAX30102_ADDR, 0x0C, 0x24)  # Red LED (W 57 0C 24)
        time.sleep(0.05)
        i2c.write(MAX30102_ADDR, 0x0D, 0x24)  # IR LED (W 57 0D 24)
        time.sleep(0.05)
        print("   ✓ LEDs configured (7mA)")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 6: Configure SpO2 Mode (W 57 0A 27 and W 57 09 03)
    print("\n[6] Configuring SpO2 Mode...")
    try:
        i2c.write(MAX30102_ADDR, 0x0A, 0x27)  # SpO2 Config (W 57 0A 27)
        time.sleep(0.05)
        i2c.write(MAX30102_ADDR, 0x09, 0x03)  # Mode Config (W 57 09 03)
        time.sleep(0.1)
        print("   ✓ SpO2 mode configured")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 7: Enable Interrupts (W 57 02 C0 and W 57 03 00)
    print("\n[7] Enabling Interrupts...")
    try:
        i2c.write(MAX30102_ADDR, 0x02, 0xC0)  # Interrupt Enable 1 (W 57 02 C0)
        time.sleep(0.05)
        i2c.write(MAX30102_ADDR, 0x03, 0x00)  # Interrupt Enable 2 (W 57 03 00)
        time.sleep(0.05)
        print("   ✓ Interrupts enabled")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 8: Verify Configuration (R 57 09)
    print("\n[8] Verifying Mode Configuration (R 57 09)...")
    try:
        time.sleep(0.1)
        mode_reg = i2c.read(MAX30102_ADDR, 0x09)
        if mode_reg is not None:
            print(f"   Read: Device 0x{MAX30102_ADDR:02X} Reg 0x09 = 0x{mode_reg:02X}")
            if mode_reg == 0x03:
                print("   ✓ Mode verified (SpO2 mode active)")
            else:
                print(f"   ⚠ Mode register = 0x{mode_reg:02X} (Expected 0x03)")
        else:
            print("   ❌ Could not read mode register")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("Configuration Complete!")
    print("=" * 60)
    print("\nReading sensor data...")
    print("Place your finger on the sensor\n")
    
    # Continuous reading loop
    try:
        sample_count = 0
        while True:
            time.sleep(0.2)
            
            # Read FIFO Write Pointer (R 57 04)
            wr_ptr = i2c.read(MAX30102_ADDR, 0x04)
            time.sleep(0.1)
            
            # Read FIFO Read Pointer (R 57 06)
            rd_ptr = i2c.read(MAX30102_ADDR, 0x06)
            time.sleep(0.1)
            
            if wr_ptr is not None and rd_ptr is not None:
                # Validate pointers (should be 0-31)
                if wr_ptr > 31 or rd_ptr > 31:
                    print(f"⚠ Invalid pointer: WR=0x{wr_ptr:02X}, RD=0x{rd_ptr:02X}")
                    continue
                
                # Calculate samples
                num_samples = (wr_ptr - rd_ptr) & 0x1F
                
                if num_samples > 0:
                    sample_count += 1
                    print(f"\n[Sample {sample_count}]")
                    print(f"  FIFO Write Ptr: 0x{wr_ptr:02X} ({wr_ptr})")
                    print(f"  FIFO Read Ptr:  0x{rd_ptr:02X} ({rd_ptr})")
                    print(f"  Samples Ready: {num_samples}")
                    
                    # Try to read FIFO data (R 57 07 multiple times)
                    print("  Reading FIFO data (R 57 07)...")
                    fifo_data = []
                    for i in range(6):  # Read 6 bytes (one sample)
                        time.sleep(0.1)
                        data = i2c.read(MAX30102_ADDR, 0x07)
                        if data is not None:
                            fifo_data.append(data)
                            print(f"    Byte {i+1}: 0x{data:02X}")
                    
                    if len(fifo_data) >= 6:
                        # Parse Red LED (first 3 bytes)
                        red = (fifo_data[0] << 16) | (fifo_data[1] << 8) | fifo_data[2]
                        red = red & 0x3FFFF
                        
                        # Parse IR LED (next 3 bytes)
                        ir = (fifo_data[3] << 16) | (fifo_data[4] << 8) | fifo_data[5]
                        ir = ir & 0x3FFFF
                        
                        print(f"\n  Red LED: {red:6d} (0x{red:05X})")
                        print(f"  IR LED:  {ir:6d} (0x{ir:05X})")
                        
                        # Finger detection
                        if ir > 50000:
                            print("  ✓✓ Finger detected! ✓✓")
                        elif ir > 10000:
                            print("  ⚠ Weak signal")
                        else:
                            print("  ✗ No finger")
                else:
                    # Read status (R 57 00)
                    status = i2c.read(MAX30102_ADDR, 0x00)
                    if status is not None:
                        print(f"  Status: 0x{status:02X} (FIFO empty)")
            
            time.sleep(0.5)
            
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("Test stopped")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()



