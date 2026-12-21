# Lupus Guard

Lupus Guard is a prototype health-monitoring system for lupus awareness. It combines an Arduino Mega-based wearable sensor device with a Streamlit dashboard that runs locally on a laptop for symptom tracking, medication management, insights, and care reminders.

> **Disclaimer:** This project is for monitoring/awareness only. It is not a medical device and does not provide diagnosis.

## Software (Dashboard)
- Live Arduino sensor readings over USB serial (real data from the wearable)
- Explainable rule-based monitoring alerts and care-action suggestions
- Symptom check-in with voice-to-text (Whisper `small` via `faster-whisper`) saved to database
- Voice assistant that extracts symptom severity and replies with spoken, safety-aware recommendations
- Medication management: reminders, taken/missed logging, 7-day adherence
- Insights: daily trends, symptom-vs-signal correlations, HTML/CSV report export
- Local SQLite storage (`data/lupus_guard.db`)

### Run
```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

### Arduino connection (laptop)
1. Flash `firmware/lupus_guard_mega/lupus.ino` to the Arduino Mega 2560 (Arduino IDE / PlatformIO).
2. Connect the Mega to the laptop via USB.
3. In the dashboard sidebar, select the COM port and baud `115200`, click **Connect Arduino**.
4. Use **Read latest serial data** or enable auto-refresh to save real sensor readings.

The Mega prints one real CSV row every 5 seconds at 115200 baud:

```text
timestamp,heart_rate,hrv,temperature_c,uv_index,activity,alert
2026-12-21T10:15:00,78,44.0,36.82,3.21,128,0
```

Notes: the first voice transcription downloads the Whisper `small` model; voice recording requires a Streamlit version that supports `st.audio_input`. Voice replies use `pyttsx3` (offline TTS) and fall back gracefully if unavailable.

## Hardware (Wearable Prototype)
**Controller:** Arduino Mega 2560 (ESP is no longer used). The app/dashboard runs on the laptop and connects to the Mega over USB/serial.

| Component | Purpose | Interface / Notes |
|---|---|---|
| MAX30102 | Heart rate / pulse oximetry (HR, HRV source) | I2C (SDA 20, SCL 21), INT D3, addr 0x57 |
| GUVA-S12SD 3528 UV Intensity Module | UV exposure | Analog (A0) |
| DS18B20 | Skin/body temperature | 1-Wire digital (D4, 4.7k pull-up) |
| DS1302 | Real-time clock (timestamps) | 3-wire digital (CLK D6, DAT D7, RST D8) |
| MPU6050 | Activity / motion | I2C (SDA 20, SCL 21), INT D2, addr 0x68 |
| 1027 Micro Vibration Motor | Haptic alert | Digital/PWM (D9) |
| OLED Display 0.96" Blue 128x64 (SSD1306) | On-device status display | I2C (SDA 20, SCL 21), addr 0x3C |

See `firmware/lupus_guard_mega/lupus.ino` for the current Arduino Mega firmware and `docs/hardware.md` for the pin map.

## Repo Structure
- `dashboard/` - Streamlit app and pages
- `backend/database/` - SQLite schema and data access
- `monitoring/` - rules engine, insights, speech-to-text, voice assistant, TTS
- `hardware/` - serial reader for Arduino Mega CSV output
- `firmware/` - Arduino Mega firmware
- `tests/` - basic monitoring, serial, and voice-assistant tests
