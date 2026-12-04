import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from streamlit_autorefresh import st_autorefresh

# ---------------------------------------------------------
# BridgeGuard - Public Dashboard Preview
# IMPORTANT: This version uses DEMO / SIMULATED data only.
# Backend API and database integration will be added later.
# ---------------------------------------------------------

st.set_page_config(
    page_title="BridgeGuard | Structural Monitoring",
    page_icon="🌉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Theme colours
NAVY = "#14243A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
MUTED = "#64748B"

# Demo values refresh every 10 seconds. This is not live hardware data.
st_autorefresh(interval=10_000, key="bridgeguard_demo_refresh")

# Keep the same demo history during a browser session, then append a new point.
if "demo_history" not in st.session_state:
    rng = np.random.default_rng(42)
    times = [datetime.now() - timedelta(minutes=5 * i) for i in range(23, -1, -1)]
    st.session_state.demo_history = pd.DataFrame({
        "Time": times,
        "Temperature (°C)": np.clip(rng.normal(30, 1.8, 24), 24, 38),
        "Humidity (%)": np.clip(rng.normal(62, 7, 24), 35, 85),
        "Vibration (units)": np.clip(rng.normal(2.0, 0.55, 24), 0.4, 4.5),
        "Accel X (g)": rng.normal(0.02, 0.04, 24),
        "Accel Y (g)": rng.normal(0.01, 0.04, 24),
        "Accel Z (g)": rng.normal(1.0, 0.035, 24),
    })
    st.session_state.last_refresh = None

def make_demo_reading():
    """Generate illustrative values until the real API is connected."""
    rng = np.random.default_rng()
    return {
        "Time": datetime.now(),
        "Temperature (°C)": float(np.clip(rng.normal(30.5, 1.3), 25, 38)),
        "Humidity (%)": float(np.clip(rng.normal(63, 5), 35, 85)),
        "Vibration (units)": float(np.clip(rng.normal(2.1, 0.45), 0.4, 5.0)),
        "Accel X (g)": float(rng.normal(0.02, 0.035)),
        "Accel Y (g)": float(rng.normal(0.01, 0.035)),
        "Accel Z (g)": float(rng.normal(1.0, 0.03)),
    }

new_reading = make_demo_reading()
history = st.session_state.demo_history
history = pd.concat([history, pd.DataFrame([new_reading])], ignore_index=True)
history = history.tail(100).reset_index(drop=True)
st.session_state.demo_history = history

latest = history.iloc[-1]
previous = history.iloc[-2]

def status_for_vibration(value):
    if value >= 3.8:
        return "High"
    if value >= 2.8:
        return "Moderate"
    return "Normal"

vibration_status = status_for_vibration(float(latest["Vibration (units)"]))
overall_status = "ATTENTION" if vibration_status == "High" else "MONITORING"

# -------------------- Sidebar --------------------
with st.sidebar:
    st.markdown(f"<h2 style='color:{NAVY}; margin-bottom:0;'>🌉 BridgeGuard</h2>", unsafe_allow_html=True)
    st.caption("Intelligent Structural Health Monitoring")
    st.divider()
    page = st.radio(
        "Navigation",
        ["Overview", "Sensor Analytics", "Crack Detection", "Environment & Risk", "Alerts & Reports"],
        index=0,
    )
    st.divider()
    st.markdown("**System status**")
    st.success("Dashboard online")
    st.warning("DEMO DATA — not connected to hardware")
    st.caption("Automatic preview refresh: every 10 seconds")
    st.caption("Backend/API integration: pending")

# -------------------- Header --------------------
st.markdown(
    f"""
    <div style="background:linear-gradient(100deg,{NAVY},#1E3A5F);
                padding:22px 26px;border-radius:14px;margin-bottom:16px;">
      <div style="color:#BFD7F2;font-size:13px;letter-spacing:1.4px;">
        STRUCTURAL HEALTH MONITORING SYSTEM
      </div>
      <div style="color:white;font-size:30px;font-weight:750;margin-top:4px;">
        BridgeGuard Dashboard
      </div>
      <div style="color:#D5E3F2;font-size:14px;margin-top:5px;">
        Sensor monitoring • Environmental tracking • Structural risk overview
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.info(
    "Preview version: the readings and charts below are simulated demonstration data. "
    "They are not coming from the ESP32-S3 yet. We will connect the dashboard to your "
    "FastAPI backend and database in the next phase."
)

# -------------------- Overview --------------------
if page == "Overview":
    st.subheader("System Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Temperature", f"{latest['Temperature (°C)']:.1f} °C",
              f"{latest['Temperature (°C)'] - previous['Temperature (°C)']:+.1f} °C")
    c2.metric("Humidity", f"{latest['Humidity (%)']:.1f} %",
              f"{latest['Humidity (%)'] - previous['Humidity (%)']:+.1f} %")
    c3.metric("Vibration level", f"{latest['Vibration (units)']:.2f}",
              f"{latest['Vibration (units)'] - previous['Vibration (units)']:+.2f}")
    c4.metric("Structural status", overall_status, vibration_status)

    st.markdown("### Sensor readings")
    left, right = st.columns(2)
    with left:
        fig = px.line(history, x="Time", y="Vibration (units)",
                      title="Piezo vibration trend", markers=True)
        fig.update_traces(line_color=TEAL)
        fig.update_layout(height=330, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        fig = px.line(history, x="Time",
                      y=["Accel X (g)", "Accel Y (g)", "Accel Z (g)"],
                      title="MPU6050 acceleration", markers=False)
        fig.update_layout(height=330, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Latest sensor data")
    display_cols = ["Time", "Temperature (°C)", "Humidity (%)",
                    "Vibration (units)", "Accel X (g)", "Accel Y (g)", "Accel Z (g)"]
    st.dataframe(history[display_cols].tail(8).sort_values("Time", ascending=False),
                 use_container_width=True, hide_index=True)

# -------------------- Sensor Analytics --------------------
elif page == "Sensor Analytics":
    st.subheader("Sensor Analytics")
    sensor_choice = st.selectbox(
        "Choose sensor parameter",
        ["Vibration (units)", "Accel X (g)", "Accel Y (g)", "Accel Z (g)",
         "Temperature (°C)", "Humidity (%)"],
    )
    fig = px.line(history, x="Time", y=sensor_choice, markers=True,
                  title=f"{sensor_choice} — recent trend")
    fig.update_layout(height=440, hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Recent readings")
    st.dataframe(history[["Time", sensor_choice]].tail(20).sort_values("Time", ascending=False),
                 use_container_width=True, hide_index=True)

# -------------------- Crack Detection --------------------
elif page == "Crack Detection":
    st.subheader("Camera-Based Crack Detection")
    st.warning("OV5640 camera integration and crack-detection model are pending.")
    a, b = st.columns([1.2, 1])
    with a:
        st.markdown("#### Camera feed / uploaded image")
        st.image(
            "https://placehold.co/900x420/14243A/FFFFFF?text=OV5640+Camera+Feed+%7C+Integration+Pending",
            use_container_width=True,
        )
    with b:
        st.markdown("#### Detection summary")
        st.metric("Detection status", "Not connected")
        st.metric("Crack classification", "Awaiting image")
        st.metric("Severity score", "—")
        st.caption("This panel will display camera images and model predictions after integration.")

# -------------------- Environment & Risk --------------------
elif page == "Environment & Risk":
    st.subheader("Environment & Risk Monitoring")
    a, b = st.columns(2)
    with a:
        st.metric("Temperature", f"{latest['Temperature (°C)']:.1f} °C")
        st.metric("Humidity", f"{latest['Humidity (%)']:.1f} %")
        env_df = history[["Time", "Temperature (°C)", "Humidity (%)"]].melt(
            id_vars="Time", var_name="Parameter", value_name="Value"
        )
        fig = px.line(env_df, x="Time", y="Value", color="Parameter",
                      title="Environmental trends", markers=True)
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)
    with b:
        st.markdown("#### Preliminary monitoring indicator")
        if latest["Temperature (°C)"] > 36 or latest["Humidity (%)"] > 80 or latest["Vibration (units)"] > 3.8:
            st.error("Elevated reading detected in the demonstration data.")
        elif latest["Temperature (°C)"] > 34 or latest["Humidity (%)"] > 72 or latest["Vibration (units)"] > 2.8:
            st.warning("Some readings are above the illustrative normal range.")
        else:
            st.success("Readings are within illustrative demonstration ranges.")
        st.caption(
            "These are example thresholds for the dashboard preview only. "
            "They are not validated engineering safety limits and must be calibrated "
            "using your sensor specifications and project testing."
        )

# -------------------- Alerts & Reports --------------------
elif page == "Alerts & Reports":
    st.subheader("Alerts & Reports")
    if vibration_status == "High":
        st.error("High vibration indicator in simulated data.")
    elif vibration_status == "Moderate":
        st.warning("Moderate vibration indicator in simulated data.")
    else:
        st.success("No high-vibration indicator in the latest simulated reading.")

    st.markdown("### Export demonstration readings")
    csv = history.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download sensor history (CSV)",
        data=csv,
        file_name="bridgeguard_demo_sensor_history.csv",
        mime="text/csv",
    )
    st.caption("The exported file contains simulated preview readings, not actual hardware data.")

# -------------------- Footer --------------------
st.divider()
st.caption(
    f"BridgeGuard | Last preview refresh: {datetime.now().strftime('%d %b %Y, %I:%M:%S %p')} "
    "| Demo build — API/database integration pending"
)
