# Lupus Guard

Lupus Guard is a prototype health-monitoring system for lupus awareness. It combines an Arduino Mega-based wearable sensor device with a Streamlit dashboard that runs locally on a laptop for symptom tracking, medication management, insights, and care reminders.

> **Disclaimer:** This project is for monitoring/awareness only. It is not a medical device and does not provide diagnosis.

## Software (Dashboard)
- Live sensor overview (simulated readings) and rule-based monitoring alerts
- Symptom check-in with voice-to-text (Whisper `small` via `faster-whisper`) saved to database
- Medication management: reminders, taken/missed logging, 7-day adherence
- Insights: daily trends, symptom-vs-signal correlations, HTML/CSV report export
- Local SQLite storage (`data/lupus_guard.db`)

### Run
```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```
Notes: first voice transcription downloads the Whisper `small` model; voice recording requires a Streamlit version that supports `st.audio_input`.

## Hardware (Wearable Prototype)
**Controller:** Arduino Mega 2560 (ESP is no longer used). The app/dashboard runs on the laptop (USB/serial connection to the Mega).

| Component | Purpose | Interface / Notes |
|---|---|---|
| MAX30102 | Heart rate / pulse oximetry (HR, HRV source) | I2C (SDA 20, SCL 21), addr 0x57 |
| GUVA-S12SD 3528 UV Intensity Module | UV exposure | Analog (A0) |
| DS18B20 | Skin/body temperature | 1-Wire digital (D4, 4.7k pull-up) |
| DS1302 | Real-time clock (timestamps) | 3-wire digital (RST D5, DAT D6, CLK D7) |
| MPU6050 | Activity / motion | I2C (SDA 20, SCL 21), addr 0x68 |
| 1027 Micro Vibration Motor | Haptic alert | Digital/PWM (D9) |
| OLED Display 0.96" Blue 128x64 (SSD1306) | On-device status display | I2C (SDA 20, SCL 21), addr 0x3C |

See `firmware/lupus_guard_mega/` for the Arduino Mega firmware skeleton and pin map.

## Repo Structure
- `dashboard/` - Streamlit app and pages
- `backend/database/` - SQLite schema and data access
- `monitoring/` - rules engine, insights, speech-to-text
- `firmware/` - Arduino Mega firmware skeleton
- `tests/` - basic monitoring/analysis tests
