# Lupus Guard Hardware (Arduino Mega)

The wearable uses an **Arduino Mega 2560** (ESP is not used). The Lupus Guard app/dashboard runs **only on the laptop** and connects to the device over USB/serial.

## Components
- Arduino Mega 2560
- MAX30102 - heart rate / pulse sensor (I2C)
- GUVA-S12SD 3528 - UV intensity module (analog)
- DS18B20 - temperature sensor (1-Wire)
- DS1302 - real-time clock module (3-wire)
- MPU6050 - accelerometer/gyro for activity (I2C)
- 1027 micro vibration motor - haptic alert (digital/PWM via driver)
- OLED Display 0.96" Blue 128x64, I2C (SSD1306), address 0x3C

## Pin Map (Mega 2560)
| Component | Pin | Notes |
|---|---|---|
| MAX30102 SDA | D20 (SDA) | I2C, shared bus, 3.3V logic |
| MAX30102 SCL | D21 (SCL) | I2C, shared bus |
| MAX30102 VIN/GND | 3.3V / GND | Use 3.3V module |
| OLED SDA/SCL | D20/D21 | I2C addr 0x3C |
| MPU6050 SDA/SCL | D20/D21 | I2C addr 0x68 (AD0=GND) |
| GUVA-S12SD OUT | A0 | Analog UV reading |
| GUVA-S12SD VCC/GND | 5V / GND | |
| DS18B20 DATA | D4 | 4.7k pull-up to VCC |
| DS18B20 VCC/GND | 5V / GND | |
| DS1302 RST (CE) | D5 | 3-wire |
| DS1302 DAT (IO) | D6 | 3-wire |
| DS1302 CLK (SCLK) | D7 | 3-wire |
| DS1302 VCC/GND | 5V / GND | Module as used |
| 1027 Vibration Motor | D9 | Through transistor/driver; do NOT drive directly from pin |

## Notes
- Mega 2560 I2C is on D20 (SDA) / D21 (SCL). All I2C devices share this bus.
- Power the MAX30102 from 3.3V (or a proper module). Confirm your module's level shifting before wiring to 5V I2C.
- GUVA-S12SD gives an analog voltage proportional to UV intensity; calibrate in firmware.
- DS18B20 requires a 4.7k ohm pull-up resistor between DATA and VCC.
- Drive the 1027 vibration motor with a transistor/MOSFET + flyback diode; do not power from the MCU pin.
- This is a prototype wiring reference, not a certified medical device design.
