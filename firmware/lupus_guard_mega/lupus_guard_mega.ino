/*
  Lupus Guard - Arduino Mega 2560 wearable prototype firmware

  Hardware:
    - MAX30102        (I2C, 0x57) heart rate / pulse
    - GUVA-S12SD      (A0)        UV intensity
    - DS18B20         (D4)        skin/body temperature
    - DS1302          (D5,D6,D7)  RTC timestamp
    - MPU6050         (I2C, 0x68) activity/motion
    - SSD1306 OLED    (I2C, 0x3C) 128x64 blue display
    - 1027 vib. motor (D9)        haptic alert

  Libraries (install via Arduino Library Manager / PlatformIO):
    - SparkFun MAX3010x Sensor Library (or compatible MAX30102 driver)
    - OneWire
    - DallasTemperature
    - Rtc by Makuna (DS1302)
    - MPU6050 (Electronic Cats / Adafruit MPU6050) or I2Cdev
    - Adafruit SSD1306 + Adafruit GFX Library

  Serial output (115200): CSV header then lines:
    timestamp,heart_rate,hrv,temperature_c,uv_index,activity,alert
*/

#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <RtcDS1302.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "MAX30105.h"
#include "heartRate.h"
#include <MPU6050.h>

// ---------------- Pins ----------------
#define PIN_UV A0
#define PIN_DS18B20 4
#define PIN_RTC_RST 5
#define PIN_RTC_DAT 6
#define PIN_RTC_CLK 7
#define PIN_VIB 9

// ---------------- OLED ----------------
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// ---------------- RTC (DS1302) ----------------
ThreeWire myWire(PIN_RTC_DAT, PIN_RTC_CLK, PIN_RTC_RST); // IO, SCLK, CE
RtcDS1302<ThreeWire> rtc(myWire);

// ---------------- DS18B20 ----------------
OneWire oneWire(PIN_DS18B20);
DallasTemperature tempSensor(&oneWire);

// ---------------- MAX30102 ----------------
MAX30105 particleSensor;
const byte RATE_SIZE = 4;
byte rates[RATE_SIZE];
byte rateSpot = 0;
long lastBeat = 0;
float beatsPerMinute = 0;
int beatAvg = 0;

// ---------------- MPU6050 ----------------
MPU6050 mpu;
long activityCount = 0;
float lastAccelMag = 0;

// ---------------- Alert thresholds (prototype) ----------------
const float UV_ALERT = 6.0;
const float TEMP_ALERT = 37.8;
const int HR_ALERT = 110;

unsigned long lastSampleMs = 0;
const unsigned long SAMPLE_INTERVAL_MS = 5000;

float readUVIndex() {
  int raw = analogRead(PIN_UV);
  float voltage = raw * (5.0 / 1023.0);
  // GUVA-S12SD: approximate UV index mapping (calibrate for your module)
  float uvIndex = voltage / 0.1; // ~0.1V per UV index (common breakout)
  if (uvIndex < 0) uvIndex = 0;
  if (uvIndex > 15) uvIndex = 15;
  return uvIndex;
}

float readTemperatureC() {
  tempSensor.requestTemperatures();
  float c = tempSensor.getTempCByIndex(0);
  if (c == DEVICE_DISCONNECTED_C) return NAN;
  return c;
}

String readTimestamp() {
  RtcDateTime now = rtc.GetDateTime();
  if (!now.IsValid()) {
    return String("2000-01-01T00:00:00");
  }
  char buf[25];
  snprintf(buf, sizeof(buf), "%04u-%02u-%02uT%02u:%02u:%02u",
           now.Year(), now.Month(), now.Day(),
           now.Hour(), now.Minute(), now.Second());
  return String(buf);
}

void updateHeartRate() {
  long irValue = particleSensor.getIR();
  if (irValue < 50000) {
    // no finger / weak signal
    return;
  }
  if (checkForBeat(irValue) == true) {
    long delta = millis() - lastBeat;
    lastBeat = millis();
    beatsPerMinute = 60 / (delta / 1000.0);
    if (beatsPerMinute < 255 && beatsPerMinute > 20) {
      rates[rateSpot++] = (byte)beatsPerMinute;
      rateSpot %= RATE_SIZE;
      beatAvg = 0;
      for (byte x = 0; x < RATE_SIZE; x++) beatAvg += rates[x];
      beatAvg /= RATE_SIZE;
    }
  }
}

void updateActivity() {
  int16_t ax, ay, az, gx, gy, gz;
  mpu.getMotion6(&ax, &ay, &az, &gx, &gy, &gz);
  float axg = ax / 16384.0;
  float ayg = ay / 16384.0;
  float azg = az / 16384.0;
  float mag = sqrt(axg * axg + ayg * ayg + azg * azg);
  float delta = fabs(mag - lastAccelMag);
  if (delta > 0.08) { // movement threshold
    activityCount++;
  }
  lastAccelMag = mag;
}

void setAlert(bool on) {
  digitalWrite(PIN_VIB, on ? HIGH : LOW);
}

void showOLED(const String &ts, int hr, float tempC, float uv, long activity, bool alert) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(F("Lupus Guard"));
  display.print(F("HR: ")); display.print(hr); display.println(F(" bpm"));
  display.print(F("Temp: ")); display.print(tempC, 1); display.println(F(" C"));
  display.print(F("UV: ")); display.print(uv, 1);
  display.print(F(" Act: ")); display.println(activity);
  display.print(F("Time: ")); display.println(ts.substring(11, 19));
  if (alert) {
    display.println(F("! ALERT"));
  } else {
    display.println(F("Status: OK"));
  }
  display.display();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_VIB, OUTPUT);
  digitalWrite(PIN_VIB, LOW);

  Wire.begin(); // Mega: SDA=20, SCL=21

  // OLED
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println(F("ERR: SSD1306 not found"));
  } else {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println(F("Lupus Guard"));
    display.println(F("Booting..."));
    display.display();
  }

  // RTC
  rtc.Begin();
  if (!rtc.GetIsRunning()) {
    rtc.SetIsRunning(true);
  }
  // Uncomment once to set RTC to compile time, then reflash without it:
  // rtc.SetDateTime(RtcDateTime(__DATE__, __TIME__));

  // DS18B20
  tempSensor.begin();

  // MAX30102
  if (!particleSensor.begin(Wire, I2C_SPEED_STANDARD)) {
    Serial.println(F("ERR: MAX30102 not found"));
  } else {
    particleSensor.setup();
    particleSensor.setPulseAmplitudeRed(0x2A);
    particleSensor.setPulseAmplitudeGreen(0);
  }

  // MPU6050
  mpu.initialize();
  if (!mpu.testConnection()) {
    Serial.println(F("ERR: MPU6050 not found"));
  }

  Serial.println(F("timestamp,heart_rate,hrv,temperature_c,uv_index,activity,alert"));
}

void loop() {
  updateHeartRate();
  updateActivity();

  unsigned long nowMs = millis();
  if (nowMs - lastSampleMs < SAMPLE_INTERVAL_MS) return;
  lastSampleMs = nowMs;

  String ts = readTimestamp();
  float tempC = readTemperatureC();
  float uv = readUVIndex();
  int hr = beatAvg;
  float hrv = 0.0; // placeholder: compute RMSSD/SDNN from RR intervals for real HRV
  long activity = activityCount;
  activityCount = 0; // reset window counter

  bool alert = (uv >= UV_ALERT) || (!isnan(tempC) && tempC >= TEMP_ALERT) || (hr > 0 && hr >= HR_ALERT);
  setAlert(alert);
  showOLED(ts, hr, isnan(tempC) ? 0.0 : tempC, uv, activity, alert);

  Serial.print(ts); Serial.print(',');
  Serial.print(hr); Serial.print(',');
  Serial.print(hrv, 1); Serial.print(',');
  if (isnan(tempC)) Serial.print(""); else Serial.print(tempC, 2);
  Serial.print(',');
  Serial.print(uv, 2); Serial.print(',');
  Serial.print(activity); Serial.print(',');
  Serial.println(alert ? 1 : 0);
}
