# 🔥 LPG Monitoring Platform

A real-time IoT monitoring system for LPG cylinders — built with FastAPI, Streamlit, and SQLite.

```
┌─────────────┐     HTTP POST     ┌──────────────┐     HTTP GET     ┌───────────────┐
│  ESP32 IoT  │  ─────────────►  │  FastAPI API │  ◄────────────  │  Streamlit UI │
│  (or sim.)  │                  │  + SQLite DB │                  │  Dashboard    │
└─────────────┘                  └──────────────┘                  └───────────────┘
```

---

## 📁 Project Structure

```
lpg_monitor/
├── backend/
│   ├── main.py              ← FastAPI app
│   └── requirements.txt
├── dashboard/
│   ├── dashboard.py         ← Streamlit app
│   └── requirements.txt
├── simulator.py             ← IoT data simulator
└── README.md
```

---

## 🚀 Quick Start (3 terminals)

### Terminal 1 — Backend API

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API will be live at: http://localhost:8000  
Swagger docs at:    http://localhost:8000/docs

---

### Terminal 2 — Seed data + run simulator

```bash
# First, seed 200 historical readings (backdated 24h)
python simulator.py --seed

# Then run live simulation
python simulator.py               # normal operation
python simulator.py --scenario leak    # triggers gas leak alerts
python simulator.py --scenario theft   # triggers weight-drop anomaly
```

---

### Terminal 3 — Dashboard

```bash
cd dashboard
pip install -r requirements.txt
streamlit run dashboard.py
```

Dashboard will open at: http://localhost:8501

---

## 🔌 API Reference

| Method | Endpoint  | Description                        |
|--------|-----------|------------------------------------|
| POST   | /data     | Ingest one sensor reading          |
| GET    | /data     | Get last N readings (default 50)   |
| GET    | /alerts   | Leak alerts + refill prediction    |
| GET    | /health   | Health check                       |

### POST /data — Sample payload

```json
{
  "gas_level": 85.4,
  "weight": 9.231,
  "timestamp": "2024-11-01T10:30:00"
}
```

### GET /alerts — Sample response

```json
{
  "alerts": [
    {
      "type": "LEAK_DETECTED",
      "message": "Gas level critical: 512.3 ppm (threshold: 400)",
      "timestamp": "2024-11-01T10:30:00",
      "severity": "CRITICAL"
    }
  ],
  "prediction": {
    "days_remaining": 18.5,
    "confidence": "high",
    "daily_consumption_kg": 0.08,
    "current_weight": 9.231,
    "current_gas": 85.4
  }
}
```

---

## 🧠 AI / Logic Summary

| Feature            | Method                                     | Threshold      |
|--------------------|--------------------------------------------|----------------|
| Leak detection     | Rule: gas_level > threshold                | 400 ppm        |
| Refill prediction  | Linear regression on weight over time      | —              |
| Anomaly detection  | Δweight between consecutive readings       | > 1.5 kg drop  |
| Low level warning  | Rule: weight < 1.0 kg                      | 1.0 kg         |

---

## 📡 Real ESP32 Integration

Replace `simulator.py` with this on your ESP32 (MicroPython or Arduino):

```cpp
// Arduino / ESP32
String payload = "{\"gas_level\":" + String(gasVal) +
                 ",\"weight\":"    + String(weightVal) +
                 ",\"timestamp\":\"" + getISO8601Time() + "\"}";

http.begin("http://<YOUR_PC_IP>:8000/data");
http.addHeader("Content-Type", "application/json");
int code = http.POST(payload);
```

Make sure your PC and ESP32 are on the same Wi-Fi network.

---

## 🧪 Testing the API manually

```bash
# Send a reading
curl -X POST http://localhost:8000/data \
  -H "Content-Type: application/json" \
  -d '{"gas_level": 450.0, "weight": 8.5}'

# Get last 10 readings
curl http://localhost:8000/data?n=10

# Get alerts
curl http://localhost:8000/alerts
```
