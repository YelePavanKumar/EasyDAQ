"""
MAX30102 Heart Rate and SpO2 Sensor Reader
Reads IR and Red LED data from the sensor via I2C
"""

import smbus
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
    
    def __init__(self, bus=1):
        """Initialize the sensor"""
        self.bus = smbus.SMBus(bus)
        self.reset()
        time.sleep(0.1)
        self.setup()
    
    def reset(self):
        """Software reset"""
        self.bus.write_byte_data(self.I2C_ADDRESS, self.REG_MODE_CONFIG, 0x40)
    
    def setup(self):
        """Configure the sensor"""
        # Set LED pulse amplitude (current)
        self.bus.write_byte_data(self.I2C_ADDRESS, self.REG_LED1_PA, 0x24)  # IR LED
        self.bus.write_byte_data(self.I2C_ADDRESS, self.REG_LED2_PA, 0x24)  # Red LED
        
        # Set SpO2 configuration: 100 samples/sec, 411us pulse width
        self.bus.write_byte_data(self.I2C_ADDRESS, self.REG_SPO2_CONFIG, 0x27)
        
        # Set Mode: SpO2 mode (Red and IR)
        self.bus.write_byte_data(self.I2C_ADDRESS, self.REG_MODE_CONFIG, 0x03)
        
    def read_fifo(self):
        """Read data from FIFO"""
        # Read FIFO pointers
        wr_ptr = self.bus.read_byte_data(self.I2C_ADDRESS, self.REG_FIFO_WR_PTR)
        rd_ptr = self.bus.read_byte_data(self.I2C_ADDRESS, self.REG_FIFO_RD_PTR)
        
        # Calculate number of samples
        num_samples = (wr_ptr - rd_ptr) & 0x1F
        
        if num_samples == 0:
            return None, None
        
        # Read FIFO data (6 bytes per sample: 3 for Red, 3 for IR)
        red_data = []
        ir_data = []
        
        for _ in range(num_samples):
            fifo_data = self.bus.read_i2c_block_data(self.I2C_ADDRESS, self.REG_FIFO_DATA, 6)
            
            # Extract Red LED data (first 3 bytes)
            red = (fifo_data[0] << 16) | (fifo_data[1] << 8) | fifo_data[2]
            red = red & 0x3FFFF  # 18-bit data
            
            # Extract IR LED data (next 3 bytes)
            ir = (fifo_data[3] << 16) | (fifo_data[4] << 8) | fifo_data[5]
            ir = ir & 0x3FFFF  # 18-bit data
            
            red_data.append(red)
            ir_data.append(ir)
        
        return red_data, ir_data

def main():
    """Main function to continuously read sensor data"""
    try:
        print("Initializing MAX30102 sensor...")
        sensor = MAX30102(bus=1)  # Use bus=1 for Raspberry Pi, may vary
        print("Sensor initialized successfully!")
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
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n\nStopping sensor reading...")
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure:")
        print("1. I2C is enabled on your device")
        print("2. MAX30102 is properly connected")
        print("3. You have necessary permissions (try with sudo)")

if __name__ == "__main__":
    main()
