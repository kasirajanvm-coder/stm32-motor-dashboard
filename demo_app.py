import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

st.set_page_config(
    page_title="STM32 Industrial Motor Monitor (Demo)",
    layout="wide",
    initial_sidebar_state="expanded"
)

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
    }
    .header-title { font-size: 24px; font-weight: 700; margin: 0; }
    .header-sub { font-size: 13px; color: #D6ECFF; margin-top: 5px; }
    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid #D0E4F7;
        border-radius: 8px;
        padding: 16px 14px;
        text-align: center;
    }
    .metric-label { font-size: 11px; font-weight: 700; color: #527191; text-transform: uppercase; }
    .metric-value { font-size: 26px; font-weight: 700; color: #0277BD; margin: 6px 0 4px 0; }
    .metric-sub { font-size: 11px; color: #708BA6; }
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
        border-left: 5px solid #2E7D32;
        background-color: #E8F5E9;
        color: #1B5E20;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar (Demo Controls)
with st.sidebar:
    st.markdown("### Demo Controls")
    scenario = st.selectbox("Select Motor Condition", ["Normal Operation", "Overload Warning", "High Temperature", "Vibration Fault"])
    st.markdown("---")
    st.caption("Mode: Preview / Static Demo")
    st.caption("Controller: STM32F103C8T6 + ESP-01")
    st.caption("Sensors: ZMPT101B, ACS712, LM35, SW-420")

# Dummy Values based on Scenario
if scenario == "Normal Operation":
    voltage, current, temperature, vib_label, vib_num, fan_status, status_txt = 228.5, 2.15, 36.4, "NORMAL", 0, "OFF", "NORMAL"
elif scenario == "Overload Warning":
    voltage, current, temperature, vib_label, vib_num, fan_status, status_txt = 219.2, 4.65, 42.8, "NORMAL", 0, "OFF", "OVERLOAD"
elif scenario == "High Temperature":
    voltage, current, temperature, vib_label, vib_num, fan_status, status_txt = 226.0, 3.10, 52.3, "NORMAL", 0, "ON", "OVER_TEMP"
else:
    voltage, current, temperature, vib_label, vib_num, fan_status, status_txt = 224.8, 3.45, 41.2, "HIGH", 1, "OFF", "VIBRATION FAULT"

# Health Score
health = 100
if voltage < 200 or voltage > 250: health -= 25
if current > 4.0: health -= 30
if temperature > 45.0: health -= 25
if vib_num == 1: health -= 25
health = max(0, health)

st.markdown("""
<div class="header-box">
    <div class="header-title">STM32 Industrial AC Motor Predictive Maintenance</div>
    <div class="header-sub">Condition Monitoring &amp; Fault Diagnosis System | Demo Dashboard</div>
</div>
""", unsafe_allow_html=True)

st.markdown(f'<div class="status-banner">MOTOR STATUS: {status_txt} | DEMO PREVIEW ACTIVE (Health Index: {health}%)</div>', unsafe_allow_html=True)

# KPI Cards
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(f'<div class="metric-card"><div class="metric-label">AC Voltage</div><div class="metric-value">{voltage:.1f} V</div><div class="metric-sub">230V Nominal</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Load Current</div><div class="metric-value">{current:.2f} A</div><div class="metric-sub">4.0A Limit</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Temperature</div><div class="metric-value">{temperature:.1f} °C</div><div class="metric-sub">Fan Trip: 45°C</div></div>', unsafe_allow_html=True)
with c4:
    vib_color = "#C62828" if vib_num == 1 else "#2E7D32"
    st.markdown(f'<div class="metric-card"><div class="metric-label">Vibration</div><div class="metric-value" style="color:{vib_color}; font-size:21px;">{vib_label}</div><div class="metric-sub">SW-420 Digital</div></div>', unsafe_allow_html=True)
with c5:
    fan_color = "#0277BD" if fan_status == "ON" else "#607D8B"
    st.markdown(f'<div class="metric-card"><div class="metric-label">Cooling Fan</div><div class="metric-value" style="color:{fan_color}; font-size:21px;">{fan_status}</div><div class="metric-sub">Relay PB1</div></div>', unsafe_allow_html=True)
with c6:
    hlth_color = "#2E7D32" if health >= 75 else ("#EF6C00" if health >= 50 else "#C62828")
    st.markdown(f'<div class="metric-card"><div class="metric-label">Health Index</div><div class="metric-value" style="color:{hlth_color};">{health}%</div><div class="metric-sub">Condition Score</div></div>', unsafe_allow_html=True)

# Gauges
st.markdown('<div class="section-heading">Parameter Gauges</div>', unsafe_allow_html=True)
g1, g2, g3 = st.columns(3)

def make_gauge(val, title, unit, min_v, max_v, warn_v, crit_v):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=val,
        number={'suffix': f" {unit}", 'font': {'size': 24, 'color': '#0F2942'}},
        title={'text': title, 'font': {'size': 15, 'color': '#335270'}},
        gauge={
            'axis': {'range': [min_v, max_v]},
            'bar': {'color': '#0277BD'},
            'steps': [
                {'range': [min_v, warn_v], 'color': '#D4EDDA'},
                {'range': [warn_v, crit_v], 'color': '#FFF3CD'},
                {'range': [crit_v, max_v], 'color': '#F8D7DA'}
            ]
        }
    ))
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=40, b=10), paper_bgcolor="#FFFFFF")
    return fig

with g1: st.plotly_chart(make_gauge(voltage, "Supply Voltage", "V", 0, 300, 245, 260), use_container_width=True)
with g2: st.plotly_chart(make_gauge(current, "Motor Current", "A", 0, 6, 3.5, 4.5), use_container_width=True)
with g3: st.plotly_chart(make_gauge(temperature, "Winding Temperature", "°C", 0, 100, 45, 65), use_container_width=True)

# Generate Dummy History for Trend Graphs
now = datetime.now(IST)
times = [(now - timedelta(seconds=5 * (14 - i))).strftime("%H:%M:%S") for i in range(15)]
v_list = [round(voltage + random.uniform(-2.5, 2.5), 1) for _ in range(15)]
c_list = [round(max(0.1, current + random.uniform(-0.15, 0.15)), 2) for _ in range(15)]
t_list = [round(temperature + random.uniform(-0.6, 0.6), 1) for _ in range(15)]
vib_list = [vib_num if i > 10 else 0 for i in range(15)]

st.markdown('<div class="section-heading">Telemetry Trend Log (Sample Data)</div>', unsafe_allow_html=True)
def make_line(x, y, title, y_label, color):
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines+markers", line=dict(color=color, width=2.5)))
    fig.update_layout(title=title, yaxis_title=y_label, height=230, margin=dict(l=20, r=20, t=35, b=20), paper_bgcolor="#FFFFFF", plot_bgcolor="#F7FBFF")
    return fig

r1c1, r1c2 = st.columns(2)
with r1c1: st.plotly_chart(make_line(times, v_list, "AC Voltage Trend", "Volts (V)", "#0277BD"), use_container_width=True)
with r1c2: st.plotly_chart(make_line(times, c_list, "Motor Current Trend", "Current (A)", "#00838F"), use_container_width=True)

r2c1, r2c2 = st.columns(2)
with r2c1: st.plotly_chart(make_line(times, t_list, "Winding Temperature Trend", "Temp (°C)", "#D84315"), use_container_width=True)
with r2c2:
    fig_v = go.Figure(go.Scatter(x=times, y=vib_list, mode="lines+markers", line=dict(color="#6A1B9A", width=2.5, shape="hv")))
    fig_v.update_layout(title="Vibration Status Trend (SW-420)", yaxis=dict(tickvals=[0, 1], ticktext=["0 (NORMAL)", "1 (HIGH)"], range=[-0.2, 1.3]), height=230, margin=dict(l=20, r=20, t=35, b=20), paper_bgcolor="#FFFFFF", plot_bgcolor="#F7FBFF")
    st.plotly_chart(fig_v, use_container_width=True)
