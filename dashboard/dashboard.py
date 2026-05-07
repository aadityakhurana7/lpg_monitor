"""
LPG Monitoring Dashboard — Streamlit
=====================================
Run:  streamlit run dashboard.py
      (make sure FastAPI is running on port 8000)
"""

import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import time

# ── Config ────────────────────────────────────────────────────────────────────
API_BASE        = "http://localhost:8000"
AUTO_REFRESH_S  = 5
GAS_LEAK_THRESH = 400.0
N_READINGS      = 60

# ── Page setup ─────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LPG Monitor",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
h1, h2, h3 { font-family: 'Space Mono', monospace; }

.metric-card {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    border-radius: 12px;
    padding: 20px 24px;
    border-left: 4px solid #0f3460;
    margin-bottom: 12px;
}
.metric-value { font-size: 2.4rem; font-weight: 700; font-family: 'Space Mono', monospace; }
.metric-label { font-size: 0.85rem; color: #888; text-transform: uppercase; letter-spacing: 1px; }

.alert-critical {
    background: linear-gradient(135deg, #3d0000, #6b0000);
    border-left: 4px solid #ff4444;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 6px 0;
    color: #ffaaaa;
}
.alert-warning {
    background: linear-gradient(135deg, #3d2800, #5c3a00);
    border-left: 4px solid #ffaa00;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 6px 0;
    color: #ffd080;
}
.alert-high {
    background: linear-gradient(135deg, #1a1a00, #3d3d00);
    border-left: 4px solid #dddd00;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 6px 0;
    color: #ffffaa;
}
.status-safe   { color: #00e676; font-weight: 700; font-size: 1.1rem; }
.status-danger { color: #ff4444; font-weight: 700; font-size: 1.1rem; }
.pred-box {
    background: linear-gradient(135deg, #0d1b2a, #1b2838);
    border: 1px solid #2a4060;
    border-radius: 10px;
    padding: 16px 20px;
    margin-top: 8px;
}
</style>
""", unsafe_allow_html=True)

# ── Data fetching ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=AUTO_REFRESH_S)
def fetch_readings(n=N_READINGS):
    try:
        r = requests.get(f"{API_BASE}/data", params={"n": n}, timeout=3)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return None

@st.cache_data(ttl=AUTO_REFRESH_S)
def fetch_alerts(n=N_READINGS):
    try:
        r = requests.get(f"{API_BASE}/alerts", params={"n": n}, timeout=3)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return None

def check_api():
    try:
        r = requests.get(f"{API_BASE}/health", timeout=2)
        return r.status_code == 200
    except:
        return False

# ── Chart helpers ──────────────────────────────────────────────────────────────
CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(15,20,40,0.6)",
    font=dict(family="DM Sans", color="#ccc"),
    margin=dict(l=10, r=10, t=30, b=10),
    xaxis=dict(gridcolor="#1e2d45", showgrid=True),
    yaxis=dict(gridcolor="#1e2d45", showgrid=True),
    hovermode="x unified",
)

def gas_chart(df):
    leak_mask = df["gas_level"] > GAS_LEAK_THRESH
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["gas_level"],
        fill="tozeroy", fillcolor="rgba(0,150,255,0.08)",
        line=dict(color="#0096ff", width=2),
        name="Gas Level (ppm)",
        hovertemplate="%{y:.1f} ppm<extra></extra>",
    ))
    # Highlight leak points
    if leak_mask.any():
        fig.add_trace(go.Scatter(
            x=df[leak_mask]["timestamp"], y=df[leak_mask]["gas_level"],
            mode="markers", marker=dict(color="#ff4444", size=10, symbol="circle"),
            name="⚠ Leak detected",
        ))
    fig.add_hline(y=GAS_LEAK_THRESH, line_dash="dot",
                  line_color="#ff4444", annotation_text="Leak Threshold")
    fig.update_layout(**CHART_LAYOUT, title="Gas Level (ppm)")
    return fig

def weight_chart(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["weight"],
        fill="tozeroy", fillcolor="rgba(0,230,118,0.08)",
        line=dict(color="#00e676", width=2),
        name="Weight (kg)",
        hovertemplate="%{y:.2f} kg<extra></extra>",
    ))
    fig.update_layout(**CHART_LAYOUT, title="Cylinder Weight (kg)")
    return fig

def gauge_chart(value, max_val, title, color):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": title, "font": {"size": 14, "family": "Space Mono"}},
        gauge={
            "axis": {"range": [0, max_val], "tickcolor": "#555"},
            "bar": {"color": color},
            "bgcolor": "#0d1b2a",
            "bordercolor": "#1e3050",
            "steps": [
                {"range": [0, max_val * 0.3], "color": "#0d1b2a"},
                {"range": [max_val * 0.3, max_val * 0.7], "color": "#112040"},
                {"range": [max_val * 0.7, max_val], "color": "#142850"},
            ],
        },
        number={"font": {"family": "Space Mono", "size": 28}},
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#ccc"),
        margin=dict(l=20, r=20, t=40, b=10),
        height=200,
    )
    return fig

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔥 LPG Monitor")
    st.markdown("---")
    api_ok = check_api()
    if api_ok:
        st.success("✅ API Connected")
    else:
        st.error("❌ API Offline")
        st.info(f"Start backend:\n```\nuvicorn main:app --reload\n```")

    st.markdown("### Settings")
    n_readings = st.slider("Readings to show", 10, 200, N_READINGS, 10)
    auto_refresh = st.toggle("Auto-refresh", value=True)
    if auto_refresh:
        st.caption(f"Refreshes every {AUTO_REFRESH_S}s")

    st.markdown("---")
    st.markdown("**Thresholds**")
    st.caption(f"Gas leak: > {GAS_LEAK_THRESH} ppm")
    st.caption("Weight drop: > 1.5 kg/reading")
    st.caption("Low level: < 1.0 kg")
    st.markdown("---")
    st.caption("LPG Monitor v1.0 · College Project")

# ── Main layout ────────────────────────────────────────────────────────────────
st.markdown("# 🔥 LPG Monitoring Platform")
st.caption(f"Last updated: {datetime.now().strftime('%H:%M:%S')}")

if not api_ok:
    st.error("Cannot connect to the FastAPI backend. Please start it first.")
    st.code("cd backend && uvicorn main:app --reload --port 8000")
    st.stop()

data    = fetch_readings(n_readings)
alerts_payload = fetch_alerts(n_readings)

if not data:
    st.warning("No data received from API. Run the data simulator to populate the database.")
    st.code("python simulator.py")
    st.stop()

df = pd.DataFrame(data)
df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values("timestamp")

latest_gas    = df["gas_level"].iloc[-1]
latest_weight = df["weight"].iloc[-1]
alerts        = (alerts_payload or {}).get("alerts", [])
prediction    = (alerts_payload or {}).get("prediction", {})

gas_status    = "LEAK" if latest_gas > GAS_LEAK_THRESH else "SAFE"
has_critical  = any(a["severity"] == "CRITICAL" for a in alerts)

# ── Row 1: Status + gauges ─────────────────────────────────────────────────────
col_status, col_g1, col_g2, col_pred = st.columns([1.2, 1, 1, 1.4])

with col_status:
    st.markdown("### System Status")
    if has_critical:
        st.markdown('<p class="status-danger">🚨 ALERT ACTIVE</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="status-safe">✅ ALL CLEAR</p>', unsafe_allow_html=True)

    st.metric("Gas Level", f"{latest_gas:.1f} ppm",
              delta=f"{latest_gas - df['gas_level'].iloc[-2]:.1f}" if len(df) > 1 else None,
              delta_color="inverse")
    st.metric("Weight", f"{latest_weight:.2f} kg",
              delta=f"{latest_weight - df['weight'].iloc[-2]:.2f}" if len(df) > 1 else None,
              delta_color="normal")

with col_g1:
    gas_color = "#ff4444" if latest_gas > GAS_LEAK_THRESH else "#0096ff"
    st.plotly_chart(gauge_chart(latest_gas, 1000, "Gas Level (ppm)", gas_color),
                    use_container_width=True, config={"displayModeBar": False})

with col_g2:
    w_color = "#ff9900" if latest_weight < 1.5 else "#00e676"
    st.plotly_chart(gauge_chart(latest_weight, 14.2, "Weight (kg)", w_color),
                    use_container_width=True, config={"displayModeBar": False})

with col_pred:
    st.markdown("### 📅 Refill Prediction")
    if prediction:
        days = prediction.get("days_remaining")
        daily = prediction.get("daily_consumption_kg")
        conf  = prediction.get("confidence", "—")
        if days is not None:
            if days <= 2:
                st.error(f"⚠️ **{days:.1f} days remaining**")
            elif days <= 7:
                st.warning(f"🟡 **{days:.1f} days remaining**")
            else:
                st.success(f"✅ **{days:.1f} days remaining**")
        else:
            st.info("Not enough data for prediction")
        if daily:
            st.caption(f"Daily consumption: **{daily:.3f} kg/day**")
        st.caption(f"Confidence: **{conf.upper()}**")
        curr_w = prediction.get("current_weight", latest_weight)
        pct = min(curr_w / 14.2 * 100, 100)
        st.progress(pct / 100, text=f"{pct:.0f}% remaining")
    else:
        st.info("Prediction unavailable")

st.markdown("---")

# ── Row 2: Charts ──────────────────────────────────────────────────────────────
c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(gas_chart(df), use_container_width=True, config={"displayModeBar": False})
with c2:
    st.plotly_chart(weight_chart(df), use_container_width=True, config={"displayModeBar": False})

st.markdown("---")

# ── Row 3: Alerts + Raw table ──────────────────────────────────────────────────
col_a, col_t = st.columns([1, 1.5])

with col_a:
    st.markdown("### 🚨 Alerts")
    if not alerts:
        st.success("✅ No active alerts")
    else:
        for alert in reversed(alerts):
            sev = alert.get("severity", "")
            cls = {
                "CRITICAL": "alert-critical",
                "HIGH":     "alert-high",
                "WARNING":  "alert-warning",
            }.get(sev, "alert-warning")
            icon = {"CRITICAL": "🚨", "HIGH": "⚠️", "WARNING": "🔶"}.get(sev, "ℹ️")
            ts_str = alert.get("timestamp", "")[:19].replace("T", " ")
            st.markdown(f"""
            <div class="{cls}">
                <strong>{icon} {alert['type'].replace('_',' ')}</strong><br>
                {alert['message']}<br>
                <small style="opacity:0.7">{ts_str}</small>
            </div>
            """, unsafe_allow_html=True)

with col_t:
    st.markdown("### 📋 Recent Readings")
    display_df = df[["timestamp", "gas_level", "weight"]].tail(15).copy()
    display_df["timestamp"] = display_df["timestamp"].dt.strftime("%H:%M:%S")
    display_df = display_df.rename(columns={
        "timestamp": "Time", "gas_level": "Gas (ppm)", "weight": "Weight (kg)"
    })
    display_df = display_df.iloc[::-1].reset_index(drop=True)
    st.dataframe(
        display_df.style.format({"Gas (ppm)": "{:.1f}", "Weight (kg)": "{:.2f}"}),
        use_container_width=True, height=320,
    )

# ── Auto-refresh ───────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(AUTO_REFRESH_S)
    st.rerun()
