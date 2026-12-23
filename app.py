import streamlit as st
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from sklearn.ensemble import RandomForestClassifier

# Indian Standard Time (IST)
IST = ZoneInfo("Asia/Kolkata")

# Page Configuration
st.set_page_config(
    page_title="STM32 Industrial Motor Monitor",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Clean Industrial Light Blue CSS
st.markdown("""
<style>
    .stApp {
        background-color: #F0F7FF;
        color: #0F2942;
        font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }
    section[data-testid="stSidebar"] {
        background-color: #E1EFFC;
        border-right: 1px solid #C2DCF5;
    }
    .header-box {
        background: linear-gradient(135deg, #0277BD 0%, #01579B 100%);
        padding: 20px 26px;
        border-radius: 10px;
        color: #FFFFFF;
        margin-bottom: 18px;
        box-shadow: 0 3px 10px rgba(2, 119, 189, 0.14);
    }
    .header-title {
        font-size: 24px;
        font-weight: 700;
        margin: 0;
        letter-spacing: 0.2px;
    }
    .header-sub {
        font-size: 13px;
        color: #D6ECFF;
        margin-top: 5px;
    }
    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid #D0E4F7;
        border-radius: 8px;
        padding: 16px 14px;
        text-align: center;
        box-shadow: 0 2px 6px rgba(15, 41, 66, 0.04);
    }
    .metric-label {
        font-size: 11px;
        font-weight: 700;
        color: #527191;
        text-transform: uppercase;
        letter-spacing: 0.7px;
    }
    .metric-value {
        font-size: 24px;
        font-weight: 700;
        color: #0277BD;
        margin: 6px 0 4px 0;
    }
    .metric-sub {
        font-size: 11px;
        color: #708BA6;
    }
    .section-heading {
        font-size: 17px;
        font-weight: 700;
        color: #0F2942;
        margin: 18px 0 10px 0;
        padding-bottom: 6px;
        border-bottom: 2px solid #D0E4F7;
    }
    .status-banner {
        padding: 11px 18px;
        border-radius: 7px;
        font-weight: 600;
        font-size: 14px;
        margin-bottom: 16px;
        border-left: 5px solid;
    }
    .status-normal {
        background-color: #E8F5E9;
        color: #1B5E20;
        border-color: #2E7D32;
    }
    .status-warning {
        background-color: #FFF8E1;
        color: #E65100;
        border-color: #EF6C00;
    }
    .status-fault {
        background-color: #FFEBEE;
        color: #B71C1C;
        border-color: #C62828;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# ML Model Setup (Random Forest Classifier) - Cached
# ---------------------------------------------------------
@st.cache_resource
def load_ml_model():
    rng = np.random.default_rng(42)
    rows = []
    # Normal Operation
    for _ in range(180):
        rows.append([rng.uniform(210, 245), rng.uniform(0.3, 3.2), rng.uniform(26, 42), 0, "NORMAL"])
    # Under Voltage
    for _ in range(100):
        rows.append([rng.uniform(60, 198), rng.uniform(0.2, 3.5), rng.uniform(26, 44), 0, "UNDER_VOLT"])
    # Over Voltage
    for _ in range(100):
        rows.append([rng.uniform(252, 290), rng.uniform(0.5, 3.8), rng.uniform(28, 44), 0, "OVER_VOLT"])
    # Overload Current
    for _ in range(100):
        rows.append([rng.uniform(205, 245), rng.uniform(4.1, 6.2), rng.uniform(35, 50), 0, "OVERLOAD"])
    # High Winding Temperature
    for _ in range(100):
        rows.append([rng.uniform(205, 245), rng.uniform(1.0, 3.8), rng.uniform(46, 85), 0, "OVER_TEMP"])
    # Abnormal Vibration
    for _ in range(100):
        rows.append([rng.uniform(205, 245), rng.uniform(0.5, 3.6), rng.uniform(28, 44), 1, "VIBRATION_FAULT"])
    # Combined / Multi-Fault
    for _ in range(120):
        v = rng.choice([rng.uniform(60, 190), rng.uniform(255, 290)])
        c = rng.uniform(3.8, 6.0)
        t = rng.uniform(46, 85)
        vib = 1
        rows.append([v, c, t, vib, "CRITICAL_MULTI_FAULT"])

    df_train = pd.DataFrame(rows, columns=["Voltage_V", "Current_A", "Temperature_C", "Vibration_State", "Label"])
    X = df_train[["Voltage_V", "Current_A", "Temperature_C", "Vibration_State"]]
    y = df_train["Label"]

    model = RandomForestClassifier(n_estimators=80, max_depth=8, random_state=42)
    model.fit(X, y)
    return model

ml_model = load_ml_model()

# Firebase Realtime Database Endpoint
FIREBASE_URL = "https://stm32-based-industrial-motor-default-rtdb.firebaseio.com/motor_monitor/live.json"

# Session State for Telemetry History
LOG_COLUMNS = [
    "Timestamp",
    "Voltage_V",
    "Current_A",
    "Temperature_C",
    "Vibration",
    "Vibration_State",
    "Cooling_Fan",
    "Rule_Status",
    "ML_Prediction",
    "ML_Confidence_%"
]
if "history" not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=LOG_COLUMNS)

# Fetch Live Data from Firebase
def get_live_data():
    try:
        res = requests.get(FIREBASE_URL, timeout=4)
        if res.status_code == 200 and res.json() is not None:
            return res.json(), True
    except Exception:
        pass
    return {
        "voltage": 0.0,
        "current": 0.0,
        "temperature": 0.0,
        "vibration": "NORMAL",
        "fan": "OFF",
        "status": "STANDBY"
    }, False

data, connected = get_live_data()

voltage = float(data.get("voltage", 0.0))
current = float(data.get("current", 0.0))
temperature = float(data.get("temperature", 0.0))
raw_vib = str(data.get("vibration", "NORMAL")).upper()
is_vib_high = raw_vib in ["HIGH", "DETECTED", "1", "TRUE", "ABNORMAL"]
vibration_label = "HIGH" if is_vib_high else "NORMAL"
vibration_num = 1 if is_vib_high else 0
fan_status = str(data.get("fan", "OFF")).upper()
motor_status = str(data.get("status", "NORMAL")).upper()

# Run ML Inference on Live Telemetry
if connected:
    live_features = pd.DataFrame(
        [[voltage, current, temperature, vibration_num]],
        columns=["Voltage_V", "Current_A", "Temperature_C", "Vibration_State"]
    )
    ml_probs = ml_model.predict_proba(live_features)[0]
    ml_classes = ml_model.classes_
    best_idx = int(np.argmax(ml_probs))
    ml_pred = str(ml_classes[best_idx])
    ml_conf = float(ml_probs[best_idx] * 100.0)
else:
    ml_probs = np.zeros(len(ml_model.classes_))
    ml_classes = ml_model.classes_
    ml_pred = "STANDBY"
    ml_conf = 0.0

# Sidebar Controls & CSV Download
with st.sidebar:
    st.markdown("### System Controls")
    refresh_rate = st.slider("Polling Interval (sec)", min_value=2, max_value=15, value=5)
    max_points = st.slider("Graph Window (samples)", min_value=10, max_value=100, value=25)

    if st.button("Reset Trend Log", use_container_width=True):
        st.session_state.history = pd.DataFrame(columns=LOG_COLUMNS)

    st.markdown("---")
    st.markdown("### Data Export")
    if not st.session_state.history.empty:
        csv_bytes = st.session_state.history.to_csv(index=False).encode("utf-8")
        file_stamp = datetime.now(IST).strftime("%Y%m%d_%I%M%S_%p")
        st.download_button(
            label="Download Telemetry CSV",
            data=csv_bytes,
            file_name=f"stm32_motor_log_{file_stamp}.csv",
            mime="text/csv",
            use_container_width=True
        )
        st.caption(f"Logged Records: {len(st.session_state.history)}")
    else:
        st.caption("Waiting for telemetry samples to enable CSV export.")

    st.markdown("---")
    st.caption("Controller: STM32F103C8T6 + ESP-01")
    st.caption("Sensors: ZMPT101B, ACS712, LM35, SW-420")
    st.caption("ML Model: Random Forest (Cloud)")

# Top Header Banner
st.markdown(f"""
<div class="header-box">
    <div class="header-title">STM32 Industrial AC Motor Predictive Maintenance</div>
    <div class="header-sub">Condition Monitoring, ML Fault Diagnosis &amp; Telemetry | Refresh Interval: {refresh_rate}s (IST)</div>
</div>
""", unsafe_allow_html=True)

# Calculate Health Score (0 - 100%)
health = 100
if voltage > 0 and (voltage < 200 or voltage > 250):
    health -= 25
if current > 4.0:
    health -= 30
if temperature > 45.0:
    health -= 25
if is_vib_high:
    health -= 25
health = max(0, health)

# Status Banner
if not connected:
    st.markdown(
        '<div class="status-banner status-warning">CONNECTION: STANDBY | Waiting for telemetry packet from STM32 + ESP-01</div>',
        unsafe_allow_html=True
    )
elif motor_status in ["FAULT", "OVERLOAD", "CRITICAL"] or health < 60 or ml_pred != "NORMAL":
    st.markdown(
        f'<div class="status-banner status-fault">RULE STATUS: {motor_status} | ML PREDICTION: {ml_pred} ({ml_conf:.1f}% conf.) | Health Index: {health}%</div>',
        unsafe_allow_html=True
    )
else:
    st.markdown(
        f'<div class="status-banner status-normal">RULE STATUS: {motor_status} | ML PREDICTION: {ml_pred} ({ml_conf:.1f}% conf.) | Health Index: {health}%</div>',
        unsafe_allow_html=True
    )

# KPI Cards Row
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(f'<div class="metric-card"><div class="metric-label">AC Voltage</div><div class="metric-value">{voltage:.1f} V</div><div class="metric-sub">230V Nominal</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Load Current</div><div class="metric-value">{current:.2f} A</div><div class="metric-sub">4.0A Limit</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Temperature</div><div class="metric-value">{temperature:.1f} °C</div><div class="metric-sub">Fan Trip: 45°C</div></div>', unsafe_allow_html=True)
with c4:
    vib_color = "#C62828" if is_vib_high else "#2E7D32"
    st.markdown(f'<div class="metric-card"><div class="metric-label">Vibration</div><div class="metric-value" style="color:{vib_color}; font-size:20px;">{vibration_label}</div><div class="metric-sub">SW-420 Digital</div></div>', unsafe_allow_html=True)
with c5:
    fan_color = "#0277BD" if fan_status == "ON" else "#607D8B"
    st.markdown(f'<div class="metric-card"><div class="metric-label">Cooling Fan</div><div class="metric-value" style="color:{fan_color}; font-size:20px;">{fan_status}</div><div class="metric-sub">Relay PB1</div></div>', unsafe_allow_html=True)
with c6:
    hlth_color = "#2E7D32" if health >= 75 else ("#EF6C00" if health >= 50 else "#C62828")
    st.markdown(f'<div class="metric-card"><div class="metric-label">Health Index</div><div class="metric-value" style="color:{hlth_color};">{health}%</div><div class="metric-sub">Condition Score</div></div>', unsafe_allow_html=True)

# Gauge Section
st.markdown('<div class="section-heading">Parameter Gauges</div>', unsafe_allow_html=True)
g1, g2, g3 = st.columns(3)

def make_gauge(val, title, unit, min_v, max_v, warn_v, crit_v):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=val,
        number={'suffix': f" {unit}", 'font': {'size': 24, 'color': '#0F2942'}},
        title={'text': title, 'font': {'size': 15, 'color': '#335270'}},
        gauge={
            'axis': {'range': [min_v, max_v], 'tickcolor': '#527191'},
            'bar': {'color': '#0277BD'},
            'bgcolor': '#E8F2FC',
            'borderwidth': 1,
            'bordercolor': '#C2DCF5',
            'steps': [
                {'range': [min_v, warn_v], 'color': '#D4EDDA'},
                {'range': [warn_v, crit_v], 'color': '#FFF3CD'},
                {'range': [crit_v, max_v], 'color': '#F8D7DA'}
            ]
        }
    ))
    fig.update_layout(
        height=230,
        margin=dict(l=20, r=20, t=40, b=10),
        paper_bgcolor="#FFFFFF",
        font={'color': '#0F2942'}
    )
    return fig

with g1:
    st.plotly_chart(make_gauge(voltage, "Supply Voltage", "V", 0, 300, 245, 260), use_container_width=True)
with g2:
    st.plotly_chart(make_gauge(current, "Motor Current", "A", 0, 6, 3.5, 4.5), use_container_width=True)
with g3:
    st.plotly_chart(make_gauge(temperature, "Winding Temperature", "°C", 0, 100, 45, 65), use_container_width=True)

# ML Fault Diagnosis Section
st.markdown('<div class="section-heading">Machine Learning Fault Diagnosis (Random Forest)</div>', unsafe_allow_html=True)
ml_c1, ml_c2 = st.columns([1, 2])
with ml_c1:
    pred_color = "#2E7D32" if ml_pred == "NORMAL" else ("#607D8B" if ml_pred == "STANDBY" else "#C62828")
    st.markdown(f"""
    <div class="metric-card" style="text-align:left; padding:20px;">
        <div class="metric-label">Predicted Condition</div>
        <div class="metric-value" style="color:{pred_color}; font-size:22px; margin:8px 0;">{ml_pred}</div>
        <div class="metric-sub">Confidence Score: <strong>{ml_conf:.1f}%</strong></div>
        <hr style="border:0; border-top:1px solid #D0E4F7; margin:12px 0;">
        <div style="font-size:12px; color:#527191;">
            Model: RandomForestClassifier (80 trees)<br>
            Inputs: Voltage, Current, Temp, Vibration
        </div>
    </div>
    """, unsafe_allow_html=True)

with ml_c2:
    prob_df = pd.DataFrame({
        "Condition": ml_classes,
        "Probability": np.round(ml_probs * 100.0, 1)
    }).sort_values("Probability", ascending=True)
    fig_ml = go.Figure(go.Bar(
        x=prob_df["Probability"],
        y=prob_df["Condition"],
        orientation="h",
        marker_color=["#C62828" if c == ml_pred and c != "NORMAL" else ("#2E7D32" if c == ml_pred else "#90CAF9") for c in prob_df["Condition"]],
        text=[f"{p:.1f}%" for p in prob_df["Probability"]],
        textposition="outside"
    ))
    fig_ml.update_layout(
        title=dict(text="Class Probability Distribution (%)", font=dict(size=14, color="#0F2942")),
        xaxis=dict(range=[0, 115], title="Probability (%)"),
        height=230,
        margin=dict(l=20, r=30, t=35, b=20),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F7FBFF",
        font=dict(color="#0F2942")
    )
    st.plotly_chart(fig_ml, use_container_width=True)

# Append History if Connected (12-hour IST AM/PM Format)
if connected:
    now_str = datetime.now(IST).strftime("%Y-%m-%d %I:%M:%S %p")
    new_row = pd.DataFrame([{
        "Timestamp": now_str,
        "Voltage_V": round(voltage, 2),
        "Current_A": round(current, 2),
        "Temperature_C": round(temperature, 2),
        "Vibration": vibration_label,
        "Vibration_State": vibration_num,
        "Cooling_Fan": fan_status,
        "Rule_Status": motor_status,
        "ML_Prediction": ml_pred,
        "ML_Confidence_%": round(ml_conf, 1)
    }])
    st.session_state.history = pd.concat([st.session_state.history, new_row], ignore_index=True).tail(500)

# 4 Separate Trend Charts (2x2 Grid)
st.markdown('<div class="section-heading">Telemetry Trend Log</div>', unsafe_allow_html=True)
if len(st.session_state.history) > 1:
    df_plot = st.session_state.history.tail(max_points).copy()
    df_plot["ShortTime"] = df_plot["Timestamp"].str.slice(11)

    def make_line_chart(x_vals, y_vals, title, y_label, line_color):
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y_vals,
            mode="lines+markers",
            line=dict(color=line_color, width=2.5),
            marker=dict(size=6)
        ))
        fig.update_layout(
            title=dict(text=title, font=dict(size=14, color="#0F2942")),
            yaxis_title=y_label,
            height=240,
            margin=dict(l=20, r=20, t=38, b=20),
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#F7FBFF",
            font=dict(color="#0F2942")
        )
        return fig

    row1_c1, row1_c2 = st.columns(2)
    with row1_c1:
        st.plotly_chart(make_line_chart(df_plot["ShortTime"], df_plot["Voltage_V"], "AC Voltage Trend", "Volts (V)", "#0277BD"), use_container_width=True)
    with row1_c2:
        st.plotly_chart(make_line_chart(df_plot["ShortTime"], df_plot["Current_A"], "Motor Current Trend", "Current (A)", "#00838F"), use_container_width=True)

    row2_c1, row2_c2 = st.columns(2)
    with row2_c1:
        st.plotly_chart(make_line_chart(df_plot["ShortTime"], df_plot["Temperature_C"], "Winding Temperature Trend", "Temp (°C)", "#D84315"), use_container_width=True)
    with row2_c2:
        fig_vib = go.Figure()
        fig_vib.add_trace(go.Scatter(
            x=df_plot["ShortTime"],
            y=df_plot["Vibration_State"],
            mode="lines+markers",
            line=dict(color="#6A1B9A", width=2.5, shape="hv"),
            marker=dict(size=7)
        ))
        fig_vib.update_layout(
            title=dict(text="Vibration Status Trend (SW-420)", font=dict(size=14, color="#0F2942")),
            yaxis=dict(
                title="State",
                tickmode="array",
                tickvals=[0, 1],
                ticktext=["0 (NORMAL)", "1 (HIGH)"],
                range=[-0.2, 1.3]
            ),
            height=240,
            margin=dict(l=20, r=20, t=38, b=20),
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#F7FBFF",
            font=dict(color="#0F2942")
        )
        st.plotly_chart(fig_vib, use_container_width=True)

    # Recent Telemetry Data Log & Export Section
    st.markdown('<div class="section-heading">Recorded Telemetry Log</div>', unsafe_allow_html=True)
    col_tbl, col_btn = st.columns([4, 1])
    with col_tbl:
        display_cols = ["Timestamp", "Voltage_V", "Current_A", "Temperature_C", "Vibration", "Cooling_Fan", "Rule_Status", "ML_Prediction", "ML_Confidence_%"]
        st.dataframe(st.session_state.history[display_cols].tail(10).iloc[::-1], use_container_width=True, hide_index=True)
    with col_btn:
        csv_main = st.session_state.history.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Export CSV File",
            data=csv_main,
            file_name=f"stm32_motor_telemetry_{datetime.now(IST).strftime('%Y%m%d_%I%M%S_%p')}.csv",
            mime="text/csv",
            use_container_width=True
        )
        st.caption(f"Total Samples: {len(st.session_state.history)}")
else:
    st.info("Collecting telemetry samples for trend plot...")

# Auto-refresh loop
time.sleep(refresh_rate)
st.rerun()
