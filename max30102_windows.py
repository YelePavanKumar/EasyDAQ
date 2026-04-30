"""
MAX30102 Heart Rate and SpO2 Sensor Reader (Windows/Serial Version)
Reads IR and Red LED data from the sensor via I2C using serial commands
Works with EasyDAQ I2C Terminal
"""

import time

class MAX30102:
    # I2C Address
    I2C_ADDRESS = 0x57
    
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
    
    def __init__(self, i2c_interface=None):
        """Initialize the sensor using I2CInterface"""
        if i2c_interface is None:
            # Try to use the I2CInterface from the execution context
            # Check if 'i2c' is available in the current namespace
            import sys
            frame = sys._getframe(1)
            if 'i2c' in frame.f_locals:
                self.i2c = frame.f_locals['i2c']
            elif 'i2c' in frame.f_globals:
                self.i2c = frame.f_globals['i2c']
            else:
                raise Exception("I2CInterface not available. Make sure you're running this in the I2C Terminal.")
        else:
            self.i2c = i2c_interface
        
        print("Initializing MAX30102 sensor...")
        # First, enable I2C interface on the device
        if hasattr(self.i2c, 'serial_conn') and self.i2c.serial_conn:
            try:
                self.i2c.serial_conn.write(b"AI2CON7B\n")
                time.sleep(0.2)
            except:
                pass
        
        self.reset()
        time.sleep(0.1)
        self.setup()
        print("Sensor initialized successfully!")
    
    def reset(self):
        """Software reset"""
        self.i2c.write(self.I2C_ADDRESS, self.REG_MODE_CONFIG, 0x40)
        time.sleep(0.5)
    
    def setup(self):
        """Configure the sensor"""
        # Set LED pulse amplitude (current)
        self.i2c.write(self.I2C_ADDRESS, self.REG_LED1_PA, 0x24)  # IR LED
        self.i2c.write(self.I2C_ADDRESS, self.REG_LED2_PA, 0x24)  # Red LED
        
        # Set SpO2 configuration: 100 samples/sec, 411us pulse width
        self.i2c.write(self.I2C_ADDRESS, self.REG_SPO2_CONFIG, 0x27)
        
        # Set Mode: SpO2 mode (Red and IR)
        self.i2c.write(self.I2C_ADDRESS, self.REG_MODE_CONFIG, 0x03)
        
        # Enable interrupts
        self.i2c.write(self.I2C_ADDRESS, self.REG_INTR_ENABLE_1, 0xC0)
        self.i2c.write(self.I2C_ADDRESS, self.REG_INTR_ENABLE_2, 0x00)
    
    def read_fifo(self):
        """Read data from FIFO"""
        # Read FIFO pointers
        wr_ptr = self.i2c.read(self.I2C_ADDRESS, self.REG_FIFO_WR_PTR)
        rd_ptr = self.i2c.read(self.I2C_ADDRESS, self.REG_FIFO_RD_PTR)
        
        if wr_ptr is None or rd_ptr is None:
            return None, None
        
        # Calculate number of samples
        num_samples = (wr_ptr - rd_ptr) & 0x1F
        
        if num_samples == 0:
            return None, None
        
        # Read FIFO data (6 bytes per sample: 3 for Red, 3 for IR)
        red_data = []
        ir_data = []
        
        # Note: Reading multiple bytes may require firmware support
        # For now, we'll read the FIFO data register multiple times
        # This is a simplified version - actual implementation may vary
        for _ in range(min(num_samples, 1)):  # Limit to 1 sample for now
            # Try to read 6 bytes (may need firmware support for block read)
            fifo_bytes = self.i2c.read_block(self.I2C_ADDRESS, self.REG_FIFO_DATA, 6)
            
            if len(fifo_bytes) >= 6:
                # Extract Red LED data (first 3 bytes)
                red = (fifo_bytes[0] << 16) | (fifo_bytes[1] << 8) | fifo_bytes[2]
                red = red & 0x3FFFF  # 18-bit data
                
                # Extract IR LED data (next 3 bytes)
                ir = (fifo_bytes[3] << 16) | (fifo_bytes[4] << 8) | fifo_bytes[5]
                ir = ir & 0x3FFFF  # 18-bit data
                
                red_data.append(red)
                ir_data.append(ir)
        
        return red_data, ir_data
    
    def read_status(self):
        """Read status registers"""
        status1 = self.i2c.read(self.I2C_ADDRESS, self.REG_INTR_STATUS_1)
        status2 = self.i2c.read(self.I2C_ADDRESS, self.REG_INTR_STATUS_2)
        return status1, status2

def main():
    """Main function to continuously read sensor data"""
    try:
        # Check if I2C interface is available (provided by I2C Terminal)
        if 'i2c' not in globals() or i2c is None:
            print("Error: I2C interface not available.")
            print("Make sure you're running this code in the I2C Terminal tab.")
            return
        
        print("Initializing MAX30102 sensor...")
        sensor = MAX30102(i2c)
        print("\nPlace your finger on the sensor...")
        print("Press Ctrl+C to stop\n")
        
        while True:
            red_data, ir_data = sensor.read_fifo()
            
            if red_data and ir_data:
                print(f"Red: {red_data[0]:6d} | IR: {ir_data[0]:6d}")
                
                # Simple finger detection
                if ir_data[0] > 50000:
                    print("  --> Finger detected!")
                else:
                    print("  --> No finger detected")
            else:
                # Read status to see what's happening
                status1, status2 = sensor.read_status()
                if status1 is not None:
                    print(f"Status: 0x{status1:02X} 0x{status2:02X if status2 else 0:02X}")
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n\nStopping sensor reading...")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        print("\nMake sure:")
        print("1. I2C interface is enabled (AI2CON7B command)")
        print("2. MAX30102 is properly connected")
        print("3. Serial connection is active")

if __name__ == "__main__":
    main()

