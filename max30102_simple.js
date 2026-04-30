// Simple MAX30102 Test - JavaScript Code
// Copy this into I2C Terminal Code Editor, select "JavaScript" from language dropdown, and run
// Requires Node.js to be installed

console.log("========================================");
console.log("MAX30102 Sensor Test");
console.log("========================================");
console.log();

// MAX30102 I2C Address
const device = 0x57;

console.log(`Device Address: 0x${device.toString(16).toUpperCase().padStart(2, '0')}`);
console.log();
console.log("Configuration Steps:");
console.log("1. Enable I2C: AI2CON7B");
console.log(`2. Reset: W ${device.toString(16).toUpperCase().padStart(2, '0')} 09 40`);
console.log(`3. Read Part ID: R ${device.toString(16).toUpperCase().padStart(2, '0')} FF`);
console.log(`4. Configure FIFO: W ${device.toString(16).toUpperCase().padStart(2, '0')} 08 4F`);
console.log(`5. Configure LEDs: W ${device.toString(16).toUpperCase().padStart(2, '0')} 0C 24, W ${device.toString(16).toUpperCase().padStart(2, '0')} 0D 24`);
console.log(`6. Configure SpO2: W ${device.toString(16).toUpperCase().padStart(2, '0')} 0A 27, W ${device.toString(16).toUpperCase().padStart(2, '0')} 09 03`);
console.log(`7. Enable Interrupts: W ${device.toString(16).toUpperCase().padStart(2, '0')} 02 C0`);

console.log();
console.log("Reading Sensor Data:");
console.log(`Read FIFO Write Pointer: R ${device.toString(16).toUpperCase().padStart(2, '0')} 04`);
console.log(`Read FIFO Read Pointer:  R ${device.toString(16).toUpperCase().padStart(2, '0')} 06`);
console.log(`Read FIFO Data:          R ${device.toString(16).toUpperCase().padStart(2, '0')} 07`);

console.log();
console.log("========================================");
console.log("Test Complete!");
console.log("========================================");



