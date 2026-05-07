"""
LPG Monitoring Platform — FastAPI Backend
==========================================
Endpoints:
  POST /data   → ingest sensor readings
  GET  /data   → fetch last N readings
  GET  /alerts → leak, anomaly, and refill prediction
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3, os, math
from datetime import datetime
from typing import Optional
import numpy as np

# ── Config ────────────────────────────────────────────────────────────────────
DB_PATH          = "lpg_data.db"
GAS_LEAK_THRESH  = 400.0   # ppm — above this → LEAK
WEIGHT_DROP_THRESH = 1.5   # kg  — sudden drop → possible theft
MIN_WEIGHT       = 0.5     # kg  — consider cylinder empty below this
REFILL_WINDOW    = 10      # readings used for consumption estimate

app = FastAPI(title="LPG Monitor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Database ──────────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                gas_level REAL    NOT NULL,
                weight    REAL    NOT NULL,
                timestamp TEXT    NOT NULL
            )
        """)
        conn.commit()

init_db()

# ── Models ────────────────────────────────────────────────────────────────────
class Reading(BaseModel):
    gas_level: float
    weight:    float
    timestamp: Optional[str] = None

# ── AI / Logic helpers ─────────────────────────────────────────────────────────
def estimate_days_remaining(weights: list[float], timestamps: list[str]) -> dict:
    """
    Linear regression on (time_index → weight) to estimate depletion.
    Falls back to average daily consumption if < 2 points.
    """
    if len(weights) < 2:
        return {"days_remaining": None, "confidence": "low",
                "daily_consumption_kg": None}

    x = list(range(len(weights)))
    x_mean = sum(x) / len(x)
    y_mean = sum(weights) / len(weights)

    numerator   = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, weights))
    denominator = sum((xi - x_mean) ** 2 for xi in x)

    if denominator == 0:
        return {"days_remaining": None, "confidence": "low",
                "daily_consumption_kg": None}

    slope = numerator / denominator  # kg per reading

    # Convert slope to daily consumption using timestamp gap
    try:
        t0 = datetime.fromisoformat(timestamps[0])
        t1 = datetime.fromisoformat(timestamps[-1])
        hours_span = max((t1 - t0).total_seconds() / 3600, 0.001)
        readings_per_day = len(weights) / (hours_span / 24)
        daily_consumption = abs(slope) * readings_per_day
    except Exception:
        daily_consumption = abs(slope)   # fallback

    current_weight = weights[-1]
    usable_weight  = max(current_weight - MIN_WEIGHT, 0)

    days_remaining = (usable_weight / daily_consumption) if daily_consumption > 0 else None

    confidence = "high" if len(weights) >= REFILL_WINDOW else "medium"

    return {
        "days_remaining":        round(days_remaining, 1) if days_remaining else None,
        "confidence":            confidence,
        "daily_consumption_kg":  round(daily_consumption, 4),
    }

def check_anomalies(rows: list) -> list[dict]:
    anomalies = []
    for i in range(1, len(rows)):
        prev_w = rows[i - 1]["weight"]
        curr_w = rows[i]["weight"]
        drop   = prev_w - curr_w
        if drop > WEIGHT_DROP_THRESH:
            anomalies.append({
                "type":      "POSSIBLE_THEFT",
                "message":   f"Weight dropped {drop:.2f} kg between readings",
                "timestamp": rows[i]["timestamp"],
                "severity":  "HIGH",
            })
    return anomalies

# ── Routes ─────────────────────────────────────────────────────────────────────
@app.post("/data", status_code=201)
def ingest_reading(reading: Reading):
    ts = reading.timestamp or datetime.utcnow().isoformat()
    with get_db() as conn:
        conn.execute(
            "INSERT INTO readings (gas_level, weight, timestamp) VALUES (?, ?, ?)",
            (reading.gas_level, reading.weight, ts),
        )
        conn.commit()
    return {"status": "ok", "timestamp": ts}


@app.get("/data")
def get_readings(n: int = Query(default=50, ge=1, le=500)):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


@app.get("/alerts")
def get_alerts(n: int = Query(default=50, ge=5, le=500)):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()

    if not rows:
        return {"alerts": [], "prediction": None}

    rows = [dict(r) for r in reversed(rows)]

    alerts = []

    # ── 1. Leak Detection ──────────────────────────────────────────────────
    latest = rows[-1]
    if latest["gas_level"] > GAS_LEAK_THRESH:
        alerts.append({
            "type":      "LEAK_DETECTED",
            "message":   f"Gas level critical: {latest['gas_level']:.1f} ppm (threshold: {GAS_LEAK_THRESH})",
            "timestamp": latest["timestamp"],
            "severity":  "CRITICAL",
        })

    # ── 2. Anomaly Detection ───────────────────────────────────────────────
    alerts.extend(check_anomalies(rows))

    # ── 3. Low-level warning ───────────────────────────────────────────────
    if latest["weight"] <= MIN_WEIGHT + 0.5:
        alerts.append({
            "type":      "LOW_LEVEL",
            "message":   f"Cylinder nearly empty: {latest['weight']:.2f} kg",
            "timestamp": latest["timestamp"],
            "severity":  "WARNING",
        })

    # ── 4. Refill Prediction ───────────────────────────────────────────────
    weights    = [r["weight"]    for r in rows[-REFILL_WINDOW:]]
    timestamps = [r["timestamp"] for r in rows[-REFILL_WINDOW:]]
    prediction = estimate_days_remaining(weights, timestamps)
    prediction["current_weight"] = latest["weight"]
    prediction["current_gas"]    = latest["gas_level"]

    return {"alerts": alerts, "prediction": prediction}


@app.get("/health")
def health():
    return {"status": "running", "db": DB_PATH}
