/*
 * Simple MAX30102 Test - C Code (Reference/Template)
 * 
 * NOTE: This is a template showing the structure.
 * For actual I2C communication in EasyDAQ, use Python instead!
 * 
 * Python version works without any compiler installation.
 * Just select "Python" from the language dropdown in I2C Terminal.
 */

#include <stdio.h>

int main() {
    printf("========================================\n");
    printf("MAX30102 Sensor Test (C Template)\n");
    printf("========================================\n\n");
    
    printf("NOTE: This C code is a reference template.\n");
    printf("For actual I2C communication, use Python!\n\n");
    
    // MAX30102 I2C Address
    int device = 0x57;
    
    printf("Device Address: 0x%02X\n", device);
    printf("\nConfiguration Steps:\n");
    printf("1. Enable I2C: AI2CON7B\n");
    printf("2. Reset: W %02X 09 40\n", device);
    printf("3. Read Part ID: R %02X FF\n", device);
    printf("4. Configure FIFO: W %02X 08 4F\n", device);
    printf("5. Configure LEDs: W %02X 0C 24, W %02X 0D 24\n", device, device);
    printf("6. Configure SpO2: W %02X 0A 27, W %02X 09 03\n", device, device);
    printf("7. Enable Interrupts: W %02X 02 C0\n", device);
    
    printf("\nReading Sensor Data:\n");
    printf("Read FIFO Write Pointer: R %02X 04\n", device);
    printf("Read FIFO Read Pointer:  R %02X 06\n", device);
    printf("Read FIFO Data:          R %02X 07\n", device);
    
    printf("\n========================================\n");
    printf("Use Python for actual I2C communication!\n");
    printf("========================================\n");
    
    return 0;
}

