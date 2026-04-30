#include "max30100.h"

static max30100_config_t *_config;

void max30100_init(max30100_config_t *config) {
    _config = config;
    
    // Reset FIFO
    max30100_reset_fifo();

    // Mode Configuration: SpO2 + HR mode
    uint8_t mode = MAX30100_MODE_SPO2_HR;
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_MODE_CONFIG, &mode, 1);
    
    // SpO2 Configuration: HI_RES 50Hz, 1600us pulse width (default)
    // 0x07: SPO2_CONFIG
    // Bit 2-4: SPO2_SR[2:0] Sample Rate (000=50Hz ... 111=1000Hz) - Default 001=100Hz?
    // Bit 0-1: LED_PW[1:0] Pulse Width (00=200us ... 11=1600us)
    uint8_t spo2_config = 0x07; // 100Hz, 1600us (3 bits SR, 2 bits PW). Check datasheet for exact setup.
    // Using simple default generic setup. 
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_SPO2_CONFIG, &spo2_config, 1);
    
    // LED Configuration: Start with generic ~27mA
    uint8_t led_config = (MAX30100_LED_CURRENT_27_1MA << 4) | MAX30100_LED_CURRENT_27_1MA;
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_LED_CONFIG, &led_config, 1);

    // Enable Interrupts (Optional, mostly for data ready)
    // uint8_t int_enable = 0x80; // A_FULL_EN
    // _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_INT_ENABLE, &int_enable, 1);
}

void max30100_set_mode(uint8_t mode) {
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_MODE_CONFIG, &mode, 1);
}

void max30100_set_led_current(uint8_t red_current, uint8_t ir_current) {
    uint8_t data = (red_current << 4) | ir_current;
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_LED_CONFIG, &data, 1);
}

void max30100_read_fifo(max30100_data_t *data) {
    uint8_t buffer[4];
    // Burst read 4 bytes (IR High, IR Low, Red High, Red Low)
    // Need to read from FIFO_DATA register
    _config->i2c_read(MAX30100_I2C_ADDRESS, MAX30100_REG_FIFO_DATA, buffer, 4);

    data->ir_raw = (buffer[0] << 8) | buffer[1];
    data->red_raw = (buffer[2] << 8) | buffer[3];
}

void max30100_reset_fifo(void) {
    uint8_t val = 0;
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_FIFO_WR_PTR, &val, 1);
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_FIFO_OVF_CTR, &val, 1);
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_FIFO_RD_PTR, &val, 1);
}

float max30100_read_temperature(void) {
    uint8_t temp_int, temp_frac;
    // Request temp read
    uint8_t mode_conf;
    _config->i2c_read(MAX30100_I2C_ADDRESS, MAX30100_REG_MODE_CONFIG, &mode_conf, 1);
    mode_conf |= 0x08; // Set TEMP_EN
    _config->i2c_write(MAX30100_I2C_ADDRESS, MAX30100_REG_MODE_CONFIG, &mode_conf, 1);

    // Wait for conversion (check datasheet, or just delay)
    // Note: Delay logic should be handled by caller or platform specific logic
    // For now we assume we read it next time or immediately if blocking.
    // Reading TEMP_INT
    _config->i2c_read(MAX30100_I2C_ADDRESS, MAX30100_REG_TEMP_INT, &temp_int, 1);
    _config->i2c_read(MAX30100_I2C_ADDRESS, MAX30100_REG_TEMP_FRAC, &temp_frac, 1);

    return (float)temp_int + (float)temp_frac * 0.0625f;
}
