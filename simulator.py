"""
LPG IoT Data Simulator
=======================
Simulates an ESP32 device sending realistic sensor data to the FastAPI backend.

Usage:
    python simulator.py                  # normal simulation, runs until Ctrl+C
    python simulator.py --seed           # seed 200 historical readings then exit
    python simulator.py --scenario leak  # force a leak event after 10 readings
"""

import requests, time, argparse, random, math
from datetime import datetime, timedelta

API_URL = "http://localhost:8000/data"
INTERVAL_SEC = 2   # seconds between readings in live mode

# ── Realistic LPG cylinder params ─────────────────────────────────────────────
FULL_WEIGHT      = 14.2   # kg full cylinder
EMPTY_WEIGHT     = 0.5    # kg tare
DAILY_CONSUMPTION = 0.08  # kg consumed per real-world day (avg)

def generate_reading(
    current_weight: float,
    scenario: str = "normal",
    reading_index: int = 0,
) -> dict:
    """Generate one realistic sensor reading."""

    # ── Weight ─────────────────────────────────────────────────────────────
    # Small per-reading consumption + noise
    per_reading_consumption = DAILY_CONSUMPTION / (24 * 3600 / INTERVAL_SEC)
    weight_noise = random.gauss(0, 0.005)
    new_weight   = max(current_weight - per_reading_consumption + weight_noise, EMPTY_WEIGHT)

    if scenario == "theft" and reading_index == 15:
        new_weight = max(new_weight - random.uniform(2.5, 4.0), EMPTY_WEIGHT)

    # ── Gas level ──────────────────────────────────────────────────────────
    # Baseline: 50–150 ppm with slow sinusoidal variation (cooking cycle)
    baseline = 80 + 40 * math.sin(reading_index / 30)
    gas_noise = random.gauss(0, 15)

    if scenario == "leak" and reading_index >= 10:
        # Spike to simulate a leak
        gas_level = random.uniform(420, 700)
    else:
        gas_level = max(baseline + gas_noise, 10)

    return {
        "gas_level": round(gas_level, 2),
        "weight":    round(new_weight, 3),
        "timestamp": datetime.utcnow().isoformat(),
    }, new_weight


def send_reading(payload: dict) -> bool:
    try:
        r = requests.post(API_URL, json=payload, timeout=3)
        r.raise_for_status()
        return True
    except Exception as e:
        print(f"  ✗ Failed to send: {e}")
        return False


def seed_historical(n: int = 200):
    """Push N backdated readings to bootstrap the database."""
    print(f"📦 Seeding {n} historical readings …")
    weight  = FULL_WEIGHT - random.uniform(2, 5)
    now     = datetime.utcnow()
    # Space readings across the last 24 hours
    delta   = timedelta(seconds=24 * 3600 / n)

    for i in range(n):
        ts = (now - timedelta(hours=24) + delta * i).isoformat()
        per_r = DAILY_CONSUMPTION / n
        weight = max(weight - per_r + random.gauss(0, 0.003), EMPTY_WEIGHT)
        gas    = max(80 + 40 * math.sin(i / 20) + random.gauss(0, 12), 10)

        payload = {
            "gas_level": round(gas, 2),
            "weight":    round(weight, 3),
            "timestamp": ts,
        }
        ok = send_reading(payload)
        status = "✓" if ok else "✗"
        if i % 20 == 0:
            print(f"  [{status}] {i+1:>3}/{n}  gas={gas:.1f} ppm  weight={weight:.3f} kg  ts={ts[:19]}")

    print("✅ Seed complete.\n")


def run_live(scenario: str = "normal"):
    print(f"🔴 Live simulation started  [scenario={scenario}]")
    print("   Press Ctrl+C to stop.\n")

    weight = FULL_WEIGHT - random.uniform(3, 6)
    i = 0
    try:
        while True:
            payload, weight = generate_reading(weight, scenario, i)
            ok = send_reading(payload)
            icon = "✅" if ok else "❌"
            print(
                f"{icon} #{i:>4}  "
                f"gas={payload['gas_level']:>7.2f} ppm  "
                f"weight={payload['weight']:>6.3f} kg  "
                f"ts={payload['timestamp'][11:19]}"
            )
            i += 1
            time.sleep(INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\n⛔ Simulation stopped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LPG IoT Simulator")
    parser.add_argument("--seed",     action="store_true",
                        help="Seed historical data and exit")
    parser.add_argument("--n",        type=int, default=200,
                        help="Number of seed readings (default 200)")
    parser.add_argument("--scenario", choices=["normal", "leak", "theft"],
                        default="normal", help="Simulation scenario")
    args = parser.parse_args()

    if args.seed:
        seed_historical(args.n)
    else:
        run_live(args.scenario)
