#ifndef MAX30100_H
#define MAX30100_H

#include <stdint.h>
#include <stdbool.h>

/* I2C Address */
#define MAX30100_I2C_ADDRESS    0x57

/* Register Addresses */
#define MAX30100_REG_INT_STATUS     0x00
#define MAX30100_REG_INT_ENABLE     0x01
#define MAX30100_REG_FIFO_WR_PTR    0x02
#define MAX30100_REG_FIFO_OVF_CTR   0x03
#define MAX30100_REG_FIFO_RD_PTR    0x04
#define MAX30100_REG_FIFO_DATA      0x05
#define MAX30100_REG_MODE_CONFIG    0x06
#define MAX30100_REG_SPO2_CONFIG    0x07
#define MAX30100_REG_LED_CONFIG     0x09
#define MAX30100_REG_TEMP_INT       0x16
#define MAX30100_REG_TEMP_FRAC      0x17
#define MAX30100_REG_REV_ID         0xFE
#define MAX30100_REG_PART_ID        0xFF

/* Bit masks and configuration constants can be added here */
#define MAX30100_MODE_HR_ONLY       0x02
#define MAX30100_MODE_SPO2_HR       0x03

/* LED Current options */
#define MAX30100_LED_CURRENT_0MA    0x00
#define MAX30100_LED_CURRENT_4_4MA  0x01
#define MAX30100_LED_CURRENT_7_6MA  0x02
#define MAX30100_LED_CURRENT_11MA   0x03
#define MAX30100_LED_CURRENT_14_2MA 0x04
#define MAX30100_LED_CURRENT_17_4MA 0x05
#define MAX30100_LED_CURRENT_20_8MA 0x06
#define MAX30100_LED_CURRENT_24MA   0x07
#define MAX30100_LED_CURRENT_27_1MA 0x08
#define MAX30100_LED_CURRENT_30_6MA 0x09
#define MAX30100_LED_CURRENT_33_8MA 0x0A
#define MAX30100_LED_CURRENT_37MA   0x0B
#define MAX30100_LED_CURRENT_40_2MA 0x0C
#define MAX30100_LED_CURRENT_43_6MA 0x0D
#define MAX30100_LED_CURRENT_46_8MA 0x0E
#define MAX30100_LED_CURRENT_50MA   0x0F

typedef struct {
    uint16_t ir_raw;
    uint16_t red_raw;
} max30100_data_t;

/* 
 * Platform specific I2C write/read function pointers 
 * reg: register address
 * data: pointer to data buffer
 * len: length of data
 */
typedef int (*i2c_write_func)(uint8_t addr, uint8_t reg, uint8_t *data, uint16_t len);
typedef int (*i2c_read_func)(uint8_t addr, uint8_t reg, uint8_t *data, uint16_t len);

typedef struct {
    i2c_write_func i2c_write;
    i2c_read_func i2c_read;
} max30100_config_t;

void max30100_init(max30100_config_t *config);
void max30100_set_mode(uint8_t mode);
void max30100_set_led_current(uint8_t red_current, uint8_t ir_current);
void max30100_read_fifo(max30100_data_t *data);
void max30100_reset_fifo(void);
float max30100_read_temperature(void);

#endif
