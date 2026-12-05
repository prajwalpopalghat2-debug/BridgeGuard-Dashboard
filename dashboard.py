
import streamlit as st
import requests
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="BridgeGuard | Structural Intelligence",
    page_icon="🌉",
    layout="wide"
)

NAVY = "#14243A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
MUTED = "#64748B"
BG = "#F3F6FA"

API_BASE_URL = "https://bridgeguard-api-nw07.onrender.com"

# Refresh dashboard every 10 seconds
st_autorefresh(
    interval=10_000,
    key="bridgeguard_live_refresh"
)

# ============================================================
# 2. PREMIUM DASHBOARD CSS
# ============================================================

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
}}

.stApp {{
    background: {BG};
}}

[data-testid="stSidebar"] {{
    background: {NAVY};
}}

[data-testid="stSidebar"] * {{
    color: #E8EEF7 !important;
}}

.block-container {{
    padding-top: 1.5rem;
    max-width: 1500px;
}}

.hero {{
    background:
        linear-gradient(
            110deg,
            rgba(20,36,58,.98),
            rgba(37,99,235,.82)
        ),
        url('https://images.unsplash.com/photo-1519501025264-65ba15a82390?w=1800')
        center/cover;

    border-radius: 20px;
    padding: 30px 34px;
    color: white;
    margin-bottom: 18px;
    box-shadow: 0 12px 30px rgba(20,36,58,.16);
}}

.kicker {{
    color: #BBD1EA;
    font-size: 11px;
    letter-spacing: 2px;
    font-weight: 800;
}}

.hero h1 {{
    font-size: 32px;
    font-weight: 800;
    margin: 7px 0 4px;
    color: white;
}}

.hero p {{
    color: #E2EAF5;
    font-size: 14px;
}}

.pill {{
    display: inline-block;
    padding: 6px 11px;
    border-radius: 30px;
    background: rgba(255,255,255,.14);
    font-size: 11px;
    font-weight: 700;
}}

.section {{
    color: {NAVY};
    font-size: 19px;
    font-weight: 800;
    margin: 12px 0;
}}

.metric {{
    background: white;
    border: 1px solid #E5EAF1;
    border-radius: 16px;
    padding: 17px 18px;
    box-shadow: 0 4px 16px rgba(20,36,58,.045);
    min-height: 118px;
}}

.label {{
    color: {MUTED};
    font-size: 12px;
    font-weight: 700;
}}

.value {{
    color: {NAVY};
    font-size: 27px;
    font-weight: 800;
    margin-top: 7px;
}}

.foot {{
    color: {MUTED};
    font-size: 11px;
    margin-top: 3px;
}}

div[data-testid="stMetric"] {{
    background: white;
    border: 1px solid #E5EAF1;
    padding: 14px 16px;
    border-radius: 14px;
}}
</style>
""", unsafe_allow_html=True)

# ============================================================
# 3. FASTAPI CONNECTION
# ============================================================

@st.cache_data(ttl=5)
def fetch_bridgeguard_data():
    """
    Fetch bridge, sensor and sensor-reading data
    from the deployed FastAPI backend.
    """

    bridges_response = requests.get(
        f"{API_BASE_URL}/api/v1/bridges",
        timeout=25
    )
    bridges_response.raise_for_status()

    sensors_response = requests.get(
        f"{API_BASE_URL}/api/v1/sensors",
        timeout=25
    )
    sensors_response.raise_for_status()

    readings_response = requests.get(
        f"{API_BASE_URL}/api/v1/sensor-data",
        params={"limit": 150},
        timeout=25
    )
    readings_response.raise_for_status()

    bridges = bridges_response.json()
    sensors = sensors_response.json()
    readings = readings_response.json()

    return bridges, sensors, readings

try:
    bridges, sensors, api_readings = fetch_bridgeguard_data()

    api_connected = True
    api_error = None

except (requests.RequestException, ValueError) as error:

    bridges = []
    sensors = []
    api_readings = []

    api_connected = False
    api_error = str(error)

# ============================================================
# 4. CONVERT API DATA INTO PANDAS DATAFRAME
# ============================================================

if api_readings:

    history = pd.DataFrame(api_readings)

    history["Timestamp"] = pd.to_datetime(
        history["reading_time"],
        errors="coerce"
    )

    history = history.rename(columns={
        "temperature": "Temperature (°C)",
        "humidity": "Humidity (%)",
        "vibration": "Vibration (units)",
        "strain": "Strain",
        "displacement": "Displacement"
    })

    # Convert available sensor values into numeric data
    numeric_columns = [
        "Temperature (°C)",
        "Humidity (%)",
        "Vibration (units)",
        "Strain",
        "Displacement"
    ]

    for column in numeric_columns:
        if column in history.columns:
            history[column] = pd.to_numeric(
                history[column],
                errors="coerce"
            )

    # MPU6050 data is not yet returned by the current API
    history["Acceleration X (g)"] = np.nan
    history["Acceleration Y (g)"] = np.nan
    history["Acceleration Z (g)"] = np.nan

    history = history.sort_values(
        "Timestamp"
    ).reset_index(drop=True)

else:

    history = pd.DataFrame(columns=[
        "reading_id",
        "sensor_id",
        "Timestamp",
        "Temperature (°C)",
        "Humidity (%)",
        "Vibration (units)",
        "Strain",
        "Displacement",
        "Acceleration X (g)",
        "Acceleration Y (g)",
        "Acceleration Z (g)"
    ])

# ============================================================
# 5. LATEST SENSOR READING
# ============================================================

if not history.empty:

    latest = history.iloc[-1]

    temperature = latest.get("Temperature (°C)")
    humidity = latest.get("Humidity (%)")
    vibration = latest.get("Vibration (units)")

    vib = (
        float(vibration)
        if pd.notna(vibration)
        else None
    )

    if vib is None:
        state = "NO DATA"
        state_color = MUTED

    elif vib >= 3.8:
        state = "HIGH"
        state_color = RED

    elif vib >= 2.8:
        state = "MODERATE"
        state_color = AMBER

    else:
        state = "NORMAL"
        state_color = TEAL

else:

    latest = None
    temperature = None
    humidity = None
    vib = None

    state = "NO DATA"
    state_color = MUTED

def format_value(value, unit="", decimals=1):

    if value is None or pd.isna(value):
        return "N/A"

    return f"{float(value):.{decimals}f}{unit}"

# ============================================================
# 6. SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🌉 BridgeGuard")

    st.caption("STRUCTURAL INTELLIGENCE PLATFORM")

    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "Command Center",
            "Sensor Intelligence",
            "Environment",
            "Crack Detection",
            "Reports & Alerts"
        ]
    )

    st.divider()

    st.markdown("**MONITORING ASSETS**")

    if bridges:

        for bridge in bridges:
            st.write(
                f"🌉 {bridge.get('bridge_name', 'Unnamed Bridge')}"
            )

    else:
        st.write("🌉 Bridge information unavailable")

    st.write("📡 ESP32-S3 Gateway")

    st.divider()

    if api_connected:
        st.write("🟢 FastAPI connected")
    else:
        st.write("🔴 FastAPI disconnected")

    st.write(f"🌉 Bridges: {len(bridges)}")
    st.write(f"📡 Sensors: {len(sensors)}")

    st.caption("BUILD 2.0 · LIVE API INTEGRATION")

# ============================================================
# 7. MAIN HERO SECTION
# ============================================================

st.markdown("""
<div class="hero">

    <div class="kicker">
        INTELLIGENT STRUCTURAL HEALTH MONITORING
    </div>

    <h1>BridgeGuard Command Center</h1>

    <p>
        A unified view of vibration, motion,
        environmental conditions and structural inspection.
    </p>

    <span class="pill">● LIVE API SYSTEM</span>
    &nbsp;
    <span class="pill">ESP32-S3 ARCHITECTURE</span>
    &nbsp;
    <span class="pill">AUTO REFRESH · 10 SEC</span>

</div>
""", unsafe_allow_html=True)

# ============================================================
# 8. API CONNECTION STATUS
# ============================================================

if api_connected:

    st.success(
        f"LIVE API CONNECTED · "
        f"{len(bridges)} bridge(s) · "
        f"{len(sensors)} sensor(s) · "
        f"{len(api_readings)} stored reading(s)"
    )

else:

    st.error(
        f"FastAPI connection failed: {api_error}"
    )

if history.empty:

    st.warning(
        "The API is reachable, but no sensor readings "
        "are currently available."
    )

# ============================================================
# 9. CHART STYLING
# ============================================================

def style_chart(fig, height=340):

    fig.update_layout(
        height=height,
        paper_bgcolor="white",
        plot_bgcolor="white",

        font=dict(
            family="DM Sans",
            color=NAVY,
            size=11
        ),

        margin=dict(
            l=12,
            r=12,
            t=48,
            b=12
        ),

        legend=dict(
            orientation="h",
            y=1.12,
            x=0
        ),

        hovermode="x unified"
    )

    fig.update_xaxes(showgrid=False)

    fig.update_yaxes(
        gridcolor="#EEF2F6",
        zeroline=False
    )

    return fig

# ============================================================
# 10. COMMAND CENTER
# ============================================================

if page == "Command Center":

    st.markdown(
        '<div class="section">Live system snapshot</div>',
        unsafe_allow_html=True
    )

    metrics = [

        (
            "AIR TEMPERATURE",
            format_value(temperature, " °C"),
            "DHT22 · API reading"
        ),

        (
            "RELATIVE HUMIDITY",
            format_value(humidity, " %"),
            "DHT22 · API reading"
        ),

        (
            "VIBRATION LEVEL",
            format_value(vib, "", 3),
            f"Piezo · {state}"
        ),

        (
            "STRUCTURAL STATUS",
            state,
            "Preliminary indicator only"
        )
    ]

    cols = st.columns(4)

    for col, (label, value, foot) in zip(cols, metrics):

        col.markdown(
            f"""
            <div class="metric">
                <div class="label">{label}</div>
                <div class="value">{value}</div>
                <div class="foot">{foot}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown(
        '<div class="section">Structural behaviour</div>',
        unsafe_allow_html=True
    )

    a, b = st.columns([1.4, 1])

    with a:

        vibration_data = history.dropna(
            subset=["Vibration (units)"]
        )

        if not vibration_data.empty:

            fig = px.line(
                vibration_data,
                x="Timestamp",
                y="Vibration (units)",
                title="Piezo vibration trend",
                markers=True
            )

            fig.update_traces(
                line=dict(color=TEAL, width=3),
                marker=dict(size=5)
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

        else:

            st.info("No vibration readings available yet.")

    with b:

        st.markdown(
            '<div class="section">MPU6050 · 3-axis acceleration</div>',
            unsafe_allow_html=True
        )

        st.info(
            "MPU6050 acceleration data is not yet provided "
            "by the current FastAPI endpoint. "
            "It will be integrated during ESP32-S3 development."
        )

    a, b = st.columns([1.2, 1])

    with a:

        st.markdown(
            '<div class="section">Environmental profile</div>',
            unsafe_allow_html=True
        )

        env_columns = [
            "Temperature (°C)",
            "Humidity (%)"
        ]

        env = history[
            ["Timestamp"] + env_columns
        ].melt(
            id_vars="Timestamp",
            var_name="Metric",
            value_name="Reading"
        ).dropna(subset=["Reading"])

        if not env.empty:

            fig = px.line(
                env,
                x="Timestamp",
                y="Reading",
                color="Metric",
                title="Temperature and humidity"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

        else:

            st.info("No environmental readings available yet.")

    with b:

        st.markdown(
            '<div class="section">Monitoring status</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f"""
            <div class="metric">
                <b>Vibration indicator:</b>
                <span style="color:{state_color};font-weight:800">
                    {state}
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.write("🟢 DHT22 · Environmental data endpoint")
        st.write("🟡 MPU6050 · Motion integration pending")
        st.write("🟡 SM111 · Dedicated piezo integration pending")
        st.write("🟡 OV5640 · Camera integration pending")

# ============================================================
# 11. SENSOR INTELLIGENCE
# ============================================================

elif page == "Sensor Intelligence":

    st.markdown(
        '<div class="section">Sensor intelligence & trends</div>',
        unsafe_allow_html=True
    )

    available_parameters = [
        "Vibration (units)",
        "Temperature (°C)",
        "Humidity (%)",
        "Strain",
        "Displacement",
        "Acceleration X (g)",
        "Acceleration Y (g)",
        "Acceleration Z (g)"
    ]

    selected = st.selectbox(
        "Select parameter",
        available_parameters
    )

    if (
        not history.empty
        and history[selected].notna().any()
    ):

        fig = px.area(
            history.dropna(subset=[selected]),
            x="Timestamp",
            y=selected,
            title=f"{selected} · recent history"
        )

        fig.update_traces(
            line_color=BLUE,
            fillcolor="rgba(37,99,235,.12)"
        )

        st.plotly_chart(
            style_chart(fig, 420),
            use_container_width=True
        )

    else:

        st.info(
            f"No {selected} readings are available from the API yet."
        )

    if not history.empty:

        st.markdown("### Recent sensor records")

        st.dataframe(
            history.sort_values(
                "Timestamp",
                ascending=False
            ).head(20),
            use_container_width=True,
            hide_index=True
        )

# ============================================================
# 12. ENVIRONMENT
# ============================================================

elif page == "Environment":

    st.markdown(
        '<div class="section">Environmental monitoring</div>',
        unsafe_allow_html=True
    )

    a, b = st.columns(2)

    a.metric(
        "Temperature",
        format_value(temperature, " °C")
    )

    b.metric(
        "Humidity",
        format_value(humidity, " %")
    )

    env = history[
        ["Timestamp", "Temperature (°C)", "Humidity (%)"]
    ].melt(
        id_vars="Timestamp",
        var_name="Metric",
        value_name="Reading"
    ).dropna(subset=["Reading"])

    if not env.empty:

        fig = px.line(
            env,
            x="Timestamp",
            y="Reading",
            color="Metric",
            title="Temperature and humidity history"
        )

        st.plotly_chart(
            style_chart(fig, 400),
            use_container_width=True
        )

    else:

        st.info("Environmental readings are not available yet.")

    st.warning(
        "Any risk thresholds shown in this dashboard are "
        "illustrative only, not validated bridge-safety limits."
    )

# ============================================================
# 13. CRACK DETECTION
# ============================================================

elif page == "Crack Detection":

    st.markdown(
        '<div class="section">Visual inspection workspace</div>',
        unsafe_allow_html=True
    )

    st.warning(
        "OV5640 camera and AI crack-classification "
        "pipeline are not connected yet."
    )

    st.image(
        "https://images.unsplash.com/photo-1519501025264-65ba15a82390?w=1400",
        caption=(
            "Illustrative infrastructure image — "
            "not a live camera feed or crack analysis."
        ),
        use_container_width=True
    )

    uploaded = st.file_uploader(
        "Preview an inspection image (optional)",
        type=["jpg", "jpeg", "png"]
    )

    if uploaded:

        st.image(
            uploaded,
            caption="Uploaded image — AI analysis is not enabled yet.",
            use_container_width=True
        )

    x, y, z = st.columns(3)

    x.metric("Camera status", "Pending")
    y.metric("Crack detection", "Not connected")
    z.metric("Severity classification", "Pending")

# ============================================================
# 14. REPORTS & ALERTS
# ============================================================

elif page == "Reports & Alerts":

    st.markdown(
        '<div class="section">Alerts & data export</div>',
        unsafe_allow_html=True
    )

    if latest is None:

        st.info("No sensor records are available for alert evaluation.")

    elif state == "HIGH":

        st.error(
            "High vibration indicator in the latest API reading."
        )

    elif state == "MODERATE":

        st.warning(
            "Moderate vibration indicator in the latest API reading."
        )

    elif state == "NO DATA":

        st.info("No vibration value is available in the latest reading.")

    else:

        st.success(
            "No high-vibration indicator in the latest API reading."
        )

    st.caption(
        "Alert bands are illustrative UI thresholds, "
        "not validated structural safety criteria."
    )

    if not history.empty:

        csv_data = history.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇ Download sensor readings (CSV)",
            csv_data,
            "bridgeguard_sensor_readings.csv",
            "text/csv"
        )

        st.dataframe(
            history.sort_values(
                "Timestamp",
                ascending=False
            ).head(25),
            use_container_width=True,
            hide_index=True
        )

# ============================================================
# 15. FOOTER
# ============================================================

st.divider()

connection_label = (
    "LIVE API CONNECTED"
    if api_connected
    else "API DISCONNECTED"
)

st.markdown(
    f"""
    <div style="
        text-align:center;
        color:{MUTED};
        font-size:11px
    ">
        BRIDGEGUARD · STRUCTURAL INTELLIGENCE PLATFORM · BUILD 2.0
        <br>
        {connection_label}
        · Last dashboard refresh:
        {datetime.now().strftime('%d %b %Y · %I:%M:%S %p')}
        <br>
        ESP32-S3 integration and camera AI pipeline pending
    </div>
    """,
    unsafe_allow_html=True
)
