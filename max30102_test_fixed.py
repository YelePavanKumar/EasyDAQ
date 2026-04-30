"""
MAX30102 Sensor Test Script (Fixed Version)
This version has improved I2C read parsing

Instructions:
1. Open EasyDAQ and connect to your device
2. Go to Protocols -> I2C
3. Copy this entire code into the Code Editor tab
4. Click "▶ Run Sequence"
5. Place your finger on the sensor and watch the readings
"""

import time

# Check if I2C interface is available
if 'i2c' not in globals() or i2c is None:
    print("❌ Error: I2C interface not available.")
    print("   Make sure you're running this in the I2C Terminal.")
    print("   Go to: Protocols -> I2C -> Code Editor tab")
else:
    # MAX30102 I2C Address
    MAX30102_ADDR = 0x57
    
    # Register Addresses
    REG_INTR_STATUS_1 = 0x00
    REG_INTR_STATUS_2 = 0x01
    REG_INTR_ENABLE_1 = 0x02
    REG_INTR_ENABLE_2 = 0x03
    REG_FIFO_WR_PTR = 0x04
    REG_FIFO_OVF_COUNTER = 0x05
    REG_FIFO_RD_PTR = 0x06
    REG_FIFO_DATA = 0x07
    REG_FIFO_CONFIG = 0x08
    REG_MODE_CONFIG = 0x09
    REG_SPO2_CONFIG = 0x0A
    REG_LED1_PA = 0x0C  # Red LED pulse amplitude
    REG_LED2_PA = 0x0D  # IR LED pulse amplitude
    
    print("=" * 60)
    print("MAX30102 Sensor Test (Fixed Version)")
    print("=" * 60)
    
    # Step 1: Enable I2C Interface
    print("\n[1/7] Enabling I2C Interface...")
    if serial_conn and serial_conn.is_open:
        try:
            serial_conn.write(b"AI2CON7B\n")
            time.sleep(0.3)  # Give more time for I2C to initialize
            print("   ✓ I2C Interface enabled")
        except Exception as e:
            print(f"   ⚠ Warning: {e}")
    
    # Step 2: Software Reset
    print("\n[2/7] Performing software reset...")
    try:
        i2c.write(MAX30102_ADDR, REG_MODE_CONFIG, 0x40)
        time.sleep(0.5)
        print("   ✓ Reset complete")
    except Exception as e:
        print(f"   ❌ Reset failed: {e}")
    
    # Step 3: Read and display Part ID (should be 0x15 for MAX30102)
    print("\n[3/7] Reading Part ID (Register 0xFF)...")
    try:
        time.sleep(0.1)  # Small delay before read
        part_id = i2c.read(MAX30102_ADDR, 0xFF)
        if part_id is not None:
            print(f"   Part ID: 0x{part_id:02X}", end="")
            if part_id == 0x15:
                print(" ✓ (MAX30102 detected)")
            else:
                print(f" ⚠ (Expected 0x15, got 0x{part_id:02X})")
        else:
            print("   ❌ Could not read Part ID")
    except Exception as e:
        print(f"   ❌ Error reading Part ID: {e}")
    
    # Step 4: Configure FIFO
    print("\n[4/7] Configuring FIFO...")
    try:
        # FIFO Config: Sample averaging = 4, FIFO rollover enabled
        i2c.write(MAX30102_ADDR, REG_FIFO_CONFIG, 0x4F)
        time.sleep(0.1)
        # Reset FIFO pointers
        i2c.write(MAX30102_ADDR, REG_FIFO_WR_PTR, 0x00)
        i2c.write(MAX30102_ADDR, REG_FIFO_OVF_COUNTER, 0x00)
        i2c.write(MAX30102_ADDR, REG_FIFO_RD_PTR, 0x00)
        print("   ✓ FIFO configured")
    except Exception as e:
        print(f"   ❌ FIFO configuration failed: {e}")
    
    # Step 5: Configure LED Pulse Amplitude
    print("\n[5/7] Configuring LED pulse amplitude...")
    try:
        # Set LED current to ~7mA (0x24 = 36 decimal)
        i2c.write(MAX30102_ADDR, REG_LED1_PA, 0x24)  # Red LED
        time.sleep(0.05)
        i2c.write(MAX30102_ADDR, REG_LED2_PA, 0x24)  # IR LED
        time.sleep(0.05)
        print("   ✓ LEDs configured (7mA)")
    except Exception as e:
        print(f"   ❌ LED configuration failed: {e}")
    
    # Step 6: Configure SpO2 Mode
    print("\n[6/7] Configuring SpO2 mode...")
    try:
        # SpO2 Config: ADC range = 4096, Sample rate = 100Hz, Pulse width = 411us
        i2c.write(MAX30102_ADDR, REG_SPO2_CONFIG, 0x27)
        time.sleep(0.05)
        # Mode Config: SpO2 mode (Red + IR LEDs)
        i2c.write(MAX30102_ADDR, REG_MODE_CONFIG, 0x03)
        time.sleep(0.1)
        print("   ✓ SpO2 mode configured (100Hz, 411us)")
    except Exception as e:
        print(f"   ❌ SpO2 configuration failed: {e}")
    
    # Step 7: Enable Interrupts
    print("\n[7/7] Enabling interrupts...")
    try:
        # Enable A_FULL and PPG_RDY interrupts
        i2c.write(MAX30102_ADDR, REG_INTR_ENABLE_1, 0xC0)
        time.sleep(0.05)
        i2c.write(MAX30102_ADDR, REG_INTR_ENABLE_2, 0x00)
        time.sleep(0.05)
        print("   ✓ Interrupts enabled")
    except Exception as e:
        print(f"   ❌ Interrupt enable failed: {e}")
    
    print("\n" + "=" * 60)
    print("Configuration Complete!")
    print("=" * 60)
    print("\nPlace your finger on the sensor and wait for readings...")
    print("Press Ctrl+C to stop\n")
    
    # Continuous reading loop
    try:
        sample_count = 0
        while True:
            # Add small delay to avoid overwhelming the serial port
            time.sleep(0.1)
            
            # Read FIFO pointers
            wr_ptr = i2c.read(MAX30102_ADDR, REG_FIFO_WR_PTR)
            time.sleep(0.05)
            rd_ptr = i2c.read(MAX30102_ADDR, REG_FIFO_RD_PTR)
            time.sleep(0.05)
            ovf_counter = i2c.read(MAX30102_ADDR, REG_FIFO_OVF_COUNTER)
            
            if wr_ptr is not None and rd_ptr is not None:
                # Validate pointers (should be 0-31 for FIFO)
                if wr_ptr > 31 or rd_ptr > 31:
                    print(f"⚠ Invalid FIFO pointer values: WR=0x{wr_ptr:02X}, RD=0x{rd_ptr:02X}")
                    print("   This might indicate a parsing error. Check I2C communication.")
                    time.sleep(0.5)
                    continue
                
                # Calculate number of samples in FIFO
                num_samples = (wr_ptr - rd_ptr) & 0x1F
                
                if num_samples > 0:
                    sample_count += 1
                    print(f"\n[Sample {sample_count}] FIFO Status:")
                    print(f"  Write Pointer: 0x{wr_ptr:02X} ({wr_ptr})")
                    print(f"  Read Pointer:  0x{rd_ptr:02X} ({rd_ptr})")
                    print(f"  Samples Ready: {num_samples}")
                    
                    if ovf_counter is not None and ovf_counter > 0:
                        print(f"  ⚠ FIFO Overflow: {ovf_counter} times")
                    
                    # Try to read FIFO data
                    print("  Reading FIFO data...")
                    fifo_data = []
                    for i in range(min(num_samples * 6, 6)):  # Limit to 6 bytes for now
                        time.sleep(0.05)  # Small delay between reads
                        data = i2c.read(MAX30102_ADDR, REG_FIFO_DATA)
                        if data is not None:
                            fifo_data.append(data)
                    
                    if len(fifo_data) >= 6:
                        # Parse Red LED data (first 3 bytes)
                        red = (fifo_data[0] << 16) | (fifo_data[1] << 8) | fifo_data[2]
                        red = red & 0x3FFFF  # 18-bit mask
                        
                        # Parse IR LED data (next 3 bytes)
                        ir = (fifo_data[3] << 16) | (fifo_data[4] << 8) | fifo_data[5]
                        ir = ir & 0x3FFFF  # 18-bit mask
                        
                        print(f"  Red LED: {red:6d} (0x{red:05X})")
                        print(f"  IR LED:  {ir:6d} (0x{ir:05X})")
                        
                        # Simple finger detection
                        if ir > 50000:
                            print("  ✓ Finger detected!")
                        elif ir > 10000:
                            print("  ⚠ Weak signal - adjust finger position")
                        else:
                            print("  ✗ No finger detected")
                else:
                    # Read status registers
                    status1 = i2c.read(MAX30102_ADDR, REG_INTR_STATUS_1)
                    time.sleep(0.05)
                    status2 = i2c.read(MAX30102_ADDR, REG_INTR_STATUS_2)
                    
                    if status1 is not None:
                        status_str = f"Status: 0x{status1:02X}"
                        if status2 is not None:
                            status_str += f" 0x{status2:02X}"
                        print(f"  {status_str} (No data in FIFO)")
            else:
                print("  ⚠ Could not read FIFO pointers")
            
            time.sleep(0.3)  # Wait 300ms between checks
            
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("Test stopped by user")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ Error during reading: {e}")
        import traceback
        traceback.print_exc()



