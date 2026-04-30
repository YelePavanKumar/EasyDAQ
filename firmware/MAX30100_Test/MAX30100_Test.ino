#include <Wire.h>
#include "src/max30100.h"

// Define the I2C read/write wrapper functions
int arduino_i2c_write(uint8_t addr, uint8_t reg, uint8_t *data, uint16_t len) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  for (uint16_t i = 0; i < len; i++) {
    Wire.write(data[i]);
  }
  return Wire.endTransmission();
}

int arduino_i2c_read(uint8_t addr, uint8_t reg, uint8_t *data, uint16_t len) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.endTransmission(false); // Restart
  Wire.requestFrom(addr, (uint8_t)len);
  
  for (uint16_t i = 0; i < len; i++) {
    if (Wire.available()) {
      data[i] = Wire.read();
    } else {
      return -1; // Error
    }
  }
  return 0; // Success
}

// Configuration struct
max30100_config_t sensor_config = {
  .i2c_write = arduino_i2c_write,
  .i2c_read = arduino_i2c_read
};

void setup() {
  Serial.begin(115200);
  Wire.begin();
  
  Serial.println("Initializing MAX30100...");
  max30100_init(&sensor_config);
  Serial.println("MAX30100 Initialized.");
}

void loop() {
  max30100_data_t data;
  max30100_read_fifo(&data);
  
  Serial.print("IR: ");
  Serial.print(data.ir_raw);
  Serial.print(" | RED: ");
  Serial.println(data.red_raw);
  
  delay(20); // 50Hz sample rate approx
}
