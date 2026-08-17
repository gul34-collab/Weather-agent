# 🌦️ Qwen 3.8 AI Weather Agent (`Qwen/Qwen3.8-2.4T-A95B-FP8`)

A state-of-the-art AI Weather Agent powered by **`Qwen/Qwen3.8-2.4T-A95B-FP8`** with live global meteorological telemetry, multi-lingual natural language reasoning (English, Urdu, Roman Urdu), automated outfit/travel advice, an interactive CLI, and a modern Glassmorphism Web App.

---

## 🌟 Key Features

1. **Powered by Qwen 3.8**: High-precision reasoning utilizing `Qwen/Qwen3.8-2.4T-A95B-FP8`.
2. **Multi-lingual Intelligence**: Fluently handles queries in English, Urdu (اردو), and Roman Urdu.
3. **Live Global Telemetry**:
   - Real-time temperature (°C), feels-like, humidity, wind speeds, and pressure.
   - 24-Hour hourly timeline and 7-day extended forecasts.
   - UV index ratings and precipitation probabilities.
4. **Actionable Recommendations**:
   - Clothing & outfit suggestions tailored to real-time temperature and rain chances.
   - Umbrella, sunglasses, and sunscreen alerts.
   - Travel & outdoor activity feasibility.
5. **Modern Glassmorphism Web Dashboard**:
   - Interactive live weather hero card and hourly/weekly forecast sliders.
   - Real-time AI chat stream with quick prompt chips.
   - Voice speech-to-text recognition.
6. **Rich Interactive CLI**:
   - Terminal-based interactive conversation with formatted weather cards.

---

## 📁 Project Structure

```
Weather agent/
├── .env                  # Configured API key & Qwen 3.8 model name
├── config.py             # Configuration loader
├── weather_service.py    # Meteorological & Geocoding service
├── agent.py              # Qwen 3.8 AI Weather Agent core logic
├── cli.py                # Terminal interactive agent interface
├── server.py             # Lightweight Web Server & REST API backend
├── requirements.txt      # Python dependencies
├── static/
│   ├── index.html        # Glassmorphic Web Dashboard HTML
│   ├── style.css         # Modern styling & animations
│   └── app.js            # Dynamic client-side logic & chat
└── README.md             # Documentation
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Interactive Terminal CLI
```bash
python cli.py
```

### 3. Run the Web Dashboard
```bash
python server.py
```
Open **http://127.0.0.1:5000** in your browser.

---

## 💬 Example Queries

- *"Karachi me mausam kaisa hai aur kya pehnu?"*
- *"Give me a 7-day forecast for London"*
- *"Will it rain in Lahore tomorrow?"*
- *"What should I pack for a trip to Tokyo this weekend?"*
- *"Islamabad weather and UV index today"*
