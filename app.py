import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# Page Setup
st.set_page_config(
    page_title="STM32 Industrial Motor AI Monitor",
    page_icon="⚡",
    layout="wide"
)

# Custom Light Blue Theme CSS
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 50%, #dbeafe 100%);
        color: #0f172a;
    }
    section[data-testid="stSidebar"] {
        background-color: #e0f2fe;
        border-right: 1px solid #bae6fd;
    }
    h1, h2, h3, .stSubheader {
        color: #0c4a6e !important;
    }
    .header-box {
        background: linear-gradient(90deg, #0284c7 0%, #0369a1 100%);
        padding: 20px 25px;
        border-radius: 14px;
        border-left: 6px solid #38bdf8;
        box-shadow: 0 4px 15px rgba(2, 132, 199, 0.25);
        margin-bottom: 20px;
    }
    .header-title {
        font-size: 28px;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
    }
    .header-sub {
        font-size: 14px;
        color: #e0f2fe;
        margin-top: 4px;
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #bae6fd;
        border-radius: 14px;
        padding: 18px;
        text-align: center;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.10);
    }
    .kpi-label {
        font-size: 13px;
        color: #475569;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }
    .kpi-value {
        font-size: 30px;
        font-weight: 800;
        color: #0284c7;
        margin: 6px 0;
    }
    .kpi-unit {
        font-size: 12px;
        color: #64748b;
    }
    .status-ok {
        background: linear-gradient(90deg, #d1fae5, #a7f3d0);
        border: 1px solid #10b981;
        color: #065f46;
        padding: 14px 20px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 16px;
        margin-bottom: 18px;
    }
    .status-fault {
        background: linear-gradient(90deg, #fee2e2, #fecaca);
        border: 1px solid #ef4444;
        color: #991b1b;
        padding: 14px 20px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 16px;
        margin-bottom: 18px;
    }
    .status-wait {
        background: linear-gradient(90deg, #dbeafe, #bfdbfe);
        border: 1px solid #3b82f6;
        color: #1e40af;
        padding: 14px 20px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 16px;
        margin-bottom: 18px;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar Controls (Delay & Graph Points)
with st.sidebar:
    st.header("⚙️ Dashboard Controls")
    refresh_sec = st.slider("Data Refresh Delay (Seconds)", min_value=3, max_value=15, value=5, step=1)
    max_points = st.slider("Graph History Points", min_value=10, max_value=40, value=15, step=5)
    if st.button("🗑️ Clear Graph History"):
        st.session_state.history = pd.DataFrame(
            columns=["Time", "Voltage (V)", "Current (A)", "Temperature (°C)", "Vibration", "Fan", "Status"]
        )
    st.markdown("---")
    st.caption("Hardware: STM32F103C8T6 + ESP-01")
    st.caption("Sensors: ZMPT101B, ACS712, LM35, SW-420")

# Auto-refresh with selected delay (Default: 5000 ms = 5 seconds)
st_autorefresh(interval=refresh_sec * 1000, key="motor_refresh")

# Firebase Realtime Database URL
FIREBASE_URL = "https://stm32-based-industrial-motor-default-rtdb.firebaseio.com/motor_monitor/live.json"

# Header Banner
st.markdown(f"""
<div class="header-box">
    <div class="header-title">⚡ STM32 Industrial AC Motor Predictive Maintenance</div>
    <div class="header-sub">Real-Time Edge Telemetry & Fault Diagnosis System • Refresh Interval: {refresh_sec}s</div>
</div>
""", unsafe_allow_html=True)

# Session State for Live Graphs
if "history" not in st.session_state:
    st.session_state.history = pd.DataFrame(
        columns=["Time", "Voltage (V)", "Current (A)", "Temperature (°C)", "Vibration", "Fan", "Status"]
    )

# Fetch Live Data from Firebase
data = None
try:
    response = requests.get(FIREBASE_URL, timeout=5)
    raw = response.json()
    if isinstance(raw, dict) and "error" not in raw:
        data = raw
except Exception:
    data = None

if data:
    voltage = float(data.get("voltage", 0.0))
    current = float(data.get("current", 0.0))
    temp = float(data.get("temperature", 0.0))
    vib = int(data.get("vibration", 0))
    fan = str(data.get("fan", "OFF"))
    status = str(data.get("status", "NORMAL"))
    live_badge = "🟢 LIVE TELEMETRY CONNECTED"
else:
    voltage, current, temp, vib, fan, status = 0.0, 0.0, 0.0, 0, "OFF", "WAITING"
    live_badge = "🟡 STANDBY MODE (Waiting for STM32 + ESP-01)"

# Calculate Motor Health Score (%)
health_score = 100
if status == "WAITING":
    health_score = 0
else:
    if voltage > 250 or (0 < voltage < 180): health_score -= 30
    if current > 4.0: health_score -= 30
    if temp >= 45.0: health_score -= 20
    if vib == 1: health_score -= 20
    health_score = max(0, health_score)

# Status Banner
if status == "NORMAL":
    st.markdown(f'<div class="status-ok">✅ MOTOR STATUS: {status} &nbsp;|&nbsp; {live_badge} &nbsp;|&nbsp; Cooling Fan: {fan}</div>', unsafe_allow_html=True)
elif status == "WAITING":
    st.markdown(f'<div class="status-wait">🔌 MOTOR STATUS: {status} &nbsp;|&nbsp; {live_badge}</div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div class="status-fault">🚨 FAULT ALERT: {status} &nbsp;|&nbsp; {live_badge} &nbsp;|&nbsp; Cooling Fan: {fan}</div>', unsafe_allow_html=True)

# Top 6 Styled KPI Cards
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AC Voltage</div><div class="kpi-value">{voltage:.1f}</div><div class="kpi-unit">Volts (230V Nominal)</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Load Current</div><div class="kpi-value" style="color:#059669;">{current:.2f}</div><div class="kpi-unit">Amperes (Max 4.0A)</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Temperature</div><div class="kpi-value" style="color:#d97706;">{temp:.1f}°C</div><div class="kpi-unit">Fan Trigger: 45°C</div></div>', unsafe_allow_html=True)
with c4:
    vib_text = "HIGH" if vib == 1 else "NORMAL"
    vib_color = "#dc2626" if vib == 1 else "#059669"
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Vibration</div><div class="kpi-value" style="color:{vib_color};">{vib_text}</div><div class="kpi-unit">SW-420 Sensor</div></div>', unsafe_allow_html=True)
with c5:
    fan_color = "#0284c7" if fan == "ON" else "#64748b"
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Cooling Fan</div><div class="kpi-value" style="color:{fan_color};">{fan}</div><div class="kpi-unit">Relay Control</div></div>', unsafe_allow_html=True)
with c6:
    score_color = "#059669" if health_score >= 80 else ("#d97706" if health_score >= 50 else "#dc2626")
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Health Index</div><div class="kpi-value" style="color:{score_color};">{health_score}%</div><div class="kpi-unit">AI Condition Score</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Gauge Meter Function (Light Blue Card Theme)
def make_gauge(val, title, min_v, max_v, warn_v, crit_v, unit):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=val,
        number={'suffix': f" {unit}", 'font': {'color': '#0f172a', 'size': 26}},
        title={'text': title, 'font': {'color': '#0c4a6e', 'size': 16}},
        gauge={
            'axis': {'range': [min_v, max_v], 'tickcolor': "#475569"},
            'bar': {'color': "#0284c7"},
            'bgcolor': "#f1f5f9",
            'steps': [
                {'range': [min_v, warn_v], 'color': "rgba(16, 185, 129, 0.25)"},
                {'range': [warn_v, crit_v], 'color': "rgba(245, 158, 11, 0.25)"},
                {'range': [crit_v, max_v], 'color': "rgba(239, 68, 68, 0.25)"}
            ],
        }
    ))
    fig.update_layout(
        paper_bgcolor="#ffffff",
        font={'color': "#0f172a"},
        height=240,
        margin=dict(l=20, r=20, t=40, b=15)
    )
    return fig

# Speedometer Gauges Row
st.subheader("🎛️ Live Parameter Gauges")
gm1, gm2, gm3 = st.columns(3)
with gm1:
    st.plotly_chart(make_gauge(voltage, "Supply Voltage", 0, 300, 240, 250, "V"), use_container_width=True)
with gm2:
    st.plotly_chart(make_gauge(current, "Motor Current", 0, 6, 3.2, 4.0, "A"), use_container_width=True)
with gm3:
    st.plotly_chart(make_gauge(temp, "Winding Temperature", 0, 100, 40, 45, "°C"), use_container_width=True)

# Append Data to History
now_str = datetime.now().strftime("%H:%M:%S")
new_row = pd.DataFrame([{
    "Time": now_str,
    "Voltage (V)": voltage,
    "Current (A)": current,
    "Temperature (°C)": temp,
    "Vibration": vib,
    "Fan": fan,
    "Status": status
}])
st.session_state.history = pd.concat([st.session_state.history, new_row], ignore_index=True).tail(max_points)
df = st.session_state.history

# Smooth Area Trend Charts
st.subheader("📈 Real-Time Telemetry Trends")
g1, g2 = st.columns(2)
with g1:
    fig_v = px.area(df, x="Time", y="Voltage (V)", title="AC Voltage Trend (V)", markers=True, color_discrete_sequence=["#0284c7"])
    fig_v.update_layout(paper_bgcolor="#ffffff", plot_bgcolor="#f0f9ff", font_color="#0f172a", height=290)
    st.plotly_chart(fig_v, use_container_width=True)

with g2:
    fig_c = px.area(df, x="Time", y="Current (A)", title="Motor Current Trend (A)", markers=True, color_discrete_sequence=["#059669"])
    fig_c.update_layout(paper_bgcolor="#ffffff", plot_bgcolor="#f0f9ff", font_color="#0f172a", height=290)
    st.plotly_chart(fig_c, use_container_width=True)

g3, g4 = st.columns(2)
with g3:
    fig_t = px.area(df, x="Time", y="Temperature (°C)", title="Temperature Trend (°C)", markers=True, color_discrete_sequence=["#d97706"])
    fig_t.update_layout(paper_bgcolor="#ffffff", plot_bgcolor="#f0f9ff", font_color="#0f172a", height=290)
    st.plotly_chart(fig_t, use_container_width=True)

with g4:
    fig_vib = px.bar(df, x="Time", y="Vibration", title="Vibration Spike Monitor (0 = Safe, 1 = Fault)", color_discrete_sequence=["#dc2626"])
    fig_vib.update_layout(paper_bgcolor="#ffffff", plot_bgcolor="#f0f9ff", font_color="#0f172a", height=290)
    st.plotly_chart(fig_vib, use_container_width=True)

# Telemetry Log Table
st.subheader("📋 Recent Sensor Log")
st.dataframe(df.iloc[::-1], use_container_width=True, height=220)