
import os
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="BridgeGuard | Structural Monitoring",
    page_icon="🌉",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE_URL = os.getenv(
    "BRIDGEGUARD_API_URL",
    "https://bridgeguard-api-nw07.onrender.com"
).rstrip("/")

NAVY = "#14243A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
MUTED = "#64748B"

# ============================================================
# 2. CUSTOM CSS
# ============================================================

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background-color: #F4F7FB;
    }}

    [data-testid="stSidebar"] {{
        background-color: {NAVY};
    }}

    [data-testid="stSidebar"] * {{
        color: #F8FAFC;
    }}

    .hero {{
        background: linear-gradient(120deg, #14243A 0%, #1E3A5F 65%, #2563EB 100%);
        padding: 32px;
        border-radius: 18px;
        margin-bottom: 25px;
        box-shadow: 0 8px 25px rgba(20,36,58,0.12);
    }}

    .hero-kicker {{
        color: #93C5FD;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        margin-bottom: 10px;
    }}

    .hero-title {{
        color: #FFFFFF;
        font-size: 34px;
        font-weight: 800;
        margin-bottom: 10px;
    }}

    .hero-description {{
        color: #DBEAFE;
        font-size: 14px;
        margin-bottom: 18px;
    }}

    .hero-pill {{
        display: inline-block;
        color: white;
        background: rgba(255,255,255,0.13);
        border: 1px solid rgba(255,255,255,0.22);
        border-radius: 25px;
        padding: 7px 12px;
        margin: 3px 5px 0 0;
        font-size: 10px;
        font-weight: 700;
    }}

    .section-heading {{
        color: {NAVY};
        font-size: 20px;
        font-weight: 800;
        margin-top: 12px;
        margin-bottom: 14px;
    }}

    .small-note {{
        color: {MUTED};
        font-size: 12px;
    }}

    div[data-testid="stMetric"] {{
        background: #FFFFFF;
        border: 1px solid #E5EAF1;
        padding: 18px;
        border-radius: 14px;
        box-shadow: 0 3px 12px rgba(15,23,42,0.04);
    }}

    div[data-testid="stMetricLabel"] {{
        color: #64748B;
        font-weight: 600;
    }}

    div[data-testid="stMetricValue"] {{
        color: {NAVY};
        font-weight: 800;
    }}

    .alert-card {{
        background: #FFFFFF;
        border: 1px solid #E5EAF1;
        border-left: 4px solid {AMBER};
        padding: 15px 18px;
        border-radius: 10px;
        margin-bottom: 10px;
    }}

    .alert-title {{
        color: {NAVY};
        font-size: 13px;
        font-weight: 800;
    }}

    .alert-description {{
        color: #64748B;
        font-size: 12px;
        margin-top: 5px;
    }}

    .stTabs [data-baseweb="tab"] {{
        font-weight: 600;
    }}

    footer {{
        visibility: hidden;
    }}
    </style>
    """,
    unsafe_allow_html=True
)

# ============================================================
# 3. API FUNCTIONS
# ============================================================

def api_get(endpoint, params=None):

    try:
        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            params=params,
            timeout=35
        )

        response.raise_for_status()

        return response.json(), None

    except requests.exceptions.Timeout:
        return None, "Backend request timed out."

    except requests.exceptions.ConnectionError:
        return None, "Could not connect to the backend."

    except requests.exceptions.HTTPError as exc:
        return None, f"Backend HTTP error: {exc}"

    except requests.exceptions.RequestException as exc:
        return None, f"API request failed: {exc}"

    except ValueError:
        return None, "Invalid JSON response from backend."

def extract_records(payload):

    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):

        for key in [
            "data",
            "items",
            "results",
            "readings",
            "bridges",
            "sensors"
        ]:

            if isinstance(payload.get(key), list):
                return payload[key]

    return []

@st.cache_data(ttl=5, show_spinner=False)
def load_dashboard_data():

    bridges_json, bridges_error = api_get(
        "/api/v1/bridges"
    )

    sensors_json, sensors_error = api_get(
        "/api/v1/sensors"
    )

    readings_json, readings_error = api_get(
        "/api/v1/sensor-data",
        params={"limit": 150}
    )

    errors = [
        error
        for error in [
            bridges_error,
            sensors_error,
            readings_error
        ]
        if error
    ]

    bridges = (
        extract_records(bridges_json)
        if bridges_json is not None else []
    )

    sensors = (
        extract_records(sensors_json)
        if sensors_json is not None else []
    )

    readings = (
        extract_records(readings_json)
        if readings_json is not None else []
    )

    return bridges, sensors, readings, errors

# ============================================================
# 4. DATA PREPARATION
# ============================================================

def prepare_readings(records):

    df = pd.DataFrame(records)

    expected_columns = [
        "sensor_id",
        "reading_time",
        "temperature",
        "humidity",
        "vibration",
        "strain",
        "displacement"
    ]

    for column in expected_columns:

        if column not in df.columns:
            df[column] = pd.NA

    if not df.empty:

        df["reading_time"] = pd.to_datetime(
            df["reading_time"],
            errors="coerce",
            utc=True
        )

        numeric_columns = [
            "temperature",
            "humidity",
            "vibration",
            "strain",
            "displacement"
        ]

        for column in numeric_columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.sort_values(
            "reading_time",
            ascending=True,
            na_position="last"
        )

    return df

def latest_value(df, column):

    if df.empty or column not in df.columns:
        return None

    values = df[column].dropna()

    if values.empty:
        return None

    return float(values.iloc[-1])

def display_metric(label, value, unit=""):

    if value is None:
        st.metric(label, "—")
    else:
        st.metric(
            label,
            f"{value:.2f}{unit}"
        )

def draw_line_chart(df, column, title, y_label):

    if df.empty:
        st.info("No sensor readings available yet.")
        return

    chart_data = df.dropna(
        subset=["reading_time", column]
    )

    if chart_data.empty:
        st.info(f"No {y_label} readings available yet.")
        return

    fig = px.line(
        chart_data,
        x="reading_time",
        y=column,
        markers=True,
        title=title
    )

    fig.update_traces(
        line=dict(
            color=BLUE,
            width=3
        ),
        marker=dict(size=6)
    )

    fig.update_layout(
        height=340,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=NAVY),
        margin=dict(l=10, r=10, t=55, b=10),
        xaxis_title="Reading Time",
        yaxis_title=y_label,
        hovermode="x unified"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ============================================================
# 5. AUTOMATIC DATA REFRESH
# ============================================================

# Refresh is enabled without displaying a refresh label.

st_autorefresh(
    interval=10000,
    key="bridgeguard_refresh"
)

bridges, sensors, raw_readings, api_errors = (
    load_dashboard_data()
)

history = prepare_readings(raw_readings)

api_connected = len(api_errors) == 0

# ============================================================
# 6. SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <div style="padding:8px 4px 22px 4px;">
            <div style="font-size:27px;font-weight:800;">
                🌉 BridgeGuard
            </div>
            <div style="font-size:10px;color:#CBD5E1;">
                STRUCTURAL MONITORING PLATFORM
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### Navigation")

    page = st.radio(
        "Navigation",
        [
            "Command Center",
            "Sensor Intelligence",
            "Environment",
            "Crack Detection",
            "Reports & Alerts"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    if api_connected:
        st.caption("● Backend API: Connected")
    else:
        st.caption("● Backend API: Disconnected")

    st.caption("BridgeGuard Monitoring System")

# ============================================================
# 7. HERO BANNER
# ============================================================

st.markdown(
    """
    <div class="hero">

        <div class="hero-kicker">
            INTELLIGENT STRUCTURAL HEALTH MONITORING
        </div>

        <div class="hero-title">
            BridgeGuard Command Center
        </div>

        <div class="hero-description">
            Real-time monitoring of bridge vibration,
            motion, environmental conditions and structural inspection.
        </div>

        <span class="hero-pill">ESP32-S3 SYSTEM</span>
        <span class="hero-pill">FASTAPI + POSTGRESQL</span>
        <span class="hero-pill">STRUCTURAL MONITORING</span>

    </div>
    """,
    unsafe_allow_html=True
)

# ============================================================
# 8. API NOTIFICATIONS
# ============================================================

if api_errors:

    for error in api_errors:
        st.warning(error)

# ============================================================
# 9. COMMAND CENTER
# ============================================================

if page == "Command Center":

    st.markdown(
        '<div class="section-heading">Bridge Health Overview</div>',
        unsafe_allow_html=True
    )

    # Latest available readings

    temperature = latest_value(history, "temperature")
    humidity = latest_value(history, "humidity")
    vibration = latest_value(history, "vibration")
    strain = latest_value(history, "strain")
    displacement = latest_value(history, "displacement")

    # SENSOR READINGS

    st.markdown("### Live Sensor Readings")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        display_metric(
            "Temperature",
            temperature,
            " °C"
        )

    with c2:
        display_metric(
            "Humidity",
            humidity,
            " %"
        )

    with c3:
        display_metric(
            "Vibration",
            vibration
        )

    with c4:
        display_metric(
            "Strain",
            strain
        )

    c5, c6, c7, c8 = st.columns(4)

    with c5:
        display_metric(
            "Displacement",
            displacement
        )

    with c6:
        st.metric(
            "Registered Bridges",
            len(bridges)
        )

    with c7:
        st.metric(
            "Registered Sensors",
            len(sensors)
        )

    with c8:
        st.metric(
            "Total Readings",
            len(history)
        )

    st.divider()

    # SYSTEM ALERTS

    st.markdown("### System Alerts")

    alerts = []

    if not api_connected:

        alerts.append((
            "API CONNECTION ISSUE",
            "The dashboard could not retrieve all backend data."
        ))

    if history.empty:

        alerts.append((
            "NO SENSOR READINGS",
            "Waiting for readings from the ESP32-S3."
        ))

    else:

        timestamps = history["reading_time"].dropna()

        if timestamps.empty:

            alerts.append((
                "READING TIME UNAVAILABLE",
                "Valid reading timestamps are not available."
            ))

        else:

            latest_timestamp = timestamps.max()

            current_time = pd.Timestamp.now(tz="UTC")

            age_seconds = (
                current_time - latest_timestamp
            ).total_seconds()

            if age_seconds > 60:

                alerts.append((
                    "NO RECENT SENSOR DATA",
                    "The latest stored reading is more than one minute old."
                ))

    alerts.append((
        "CAMERA INTEGRATION PENDING",
        "OV5640 image capture and AI crack detection are not connected yet."
    ))

    if alerts:

        for title, description in alerts:

            st.markdown(
                f"""
                <div class="alert-card">
                    <div class="alert-title">
                        {title}
                    </div>
                    <div class="alert-description">
                        {description}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    else:

        st.success("No system notices.")

    st.caption(
        "These are software and data-status notices, "
        "not validated structural safety warnings."
    )

    st.divider()

    # SENSOR CHARTS

    st.markdown("### Sensor Performance Trends")

    chart1, chart2 = st.columns(2)

    with chart1:

        draw_line_chart(
            history,
            "temperature",
            "Temperature Monitoring",
            "Temperature (°C)"
        )

    with chart2:

        draw_line_chart(
            history,
            "vibration",
            "Vibration Monitoring",
            "Vibration (API units)"
        )

    st.divider()

    st.markdown("### Bridge Information")

    if bridges:

        st.dataframe(
            pd.DataFrame(bridges),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No bridge records available.")

# ============================================================
# 10. SENSOR INTELLIGENCE
# ============================================================

elif page == "Sensor Intelligence":

    st.markdown(
        '<div class="section-heading">Sensor Intelligence</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Registered Sensors")

    if sensors:

        st.dataframe(
            pd.DataFrame(sensors),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No registered sensors available.")

    st.divider()

    st.markdown("### Sensor Analysis")

    available_channels = [
        column
        for column in [
            "temperature",
            "humidity",
            "vibration",
            "strain",
            "displacement"
        ]
        if column in history.columns
        and history[column].notna().any()
    ]

    if available_channels:

        selected_channel = st.selectbox(
            "Select sensor channel",
            available_channels
        )

        draw_line_chart(
            history,
            selected_channel,
            f"{selected_channel.title()} Analysis",
            selected_channel.title()
        )

        st.markdown("### Sensor Records")

        st.dataframe(
            history.sort_values(
                "reading_time",
                ascending=False,
                na_position="last"
            ),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("Sensor readings will appear here after data is received.")

# ============================================================
# 11. ENVIRONMENT
# ============================================================

elif page == "Environment":

    st.markdown(
        '<div class="section-heading">Environmental Monitoring</div>',
        unsafe_allow_html=True
    )

    temperature = latest_value(
        history,
        "temperature"
    )

    humidity = latest_value(
        history,
        "humidity"
    )

    col1, col2 = st.columns(2)

    with col1:

        display_metric(
            "Temperature",
            temperature,
            " °C"
        )

    with col2:

        display_metric(
            "Humidity",
            humidity,
            " %"
        )

    st.divider()

    chart1, chart2 = st.columns(2)

    with chart1:

        draw_line_chart(
            history,
            "temperature",
            "Temperature Trend",
            "Temperature (°C)"
        )

    with chart2:

        draw_line_chart(
            history,
            "humidity",
            "Humidity Trend",
            "Humidity (%)"
        )

# ============================================================
# 12. CRACK DETECTION
# ============================================================

elif page == "Crack Detection":

    st.markdown(
        '<div class="section-heading">AI Crack Detection</div>',
        unsafe_allow_html=True
    )

    st.info(
        "OV5640 camera integration and AI crack classification "
        "are currently pending."
    )

    st.markdown("### Planned Inspection Pipeline")

    pipeline = [
        ("01", "Image Capture", "OV5640 camera module"),
        ("02", "Image Transfer", "ESP32-S3 to FastAPI"),
        ("03", "Image Processing", "Python image processing"),
        ("04", "Crack Classification", "AI/ML severity classification"),
        ("05", "Inspection Results", "Store and display inspection records")
    ]

    for number, title, description in pipeline:

        st.markdown(
            f"""
            <div class="alert-card">
                <div class="alert-title">
                    {number} · {title}
                </div>
                <div class="alert-description">
                    {description}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

# ============================================================
# 13. REPORTS & ALERTS
# ============================================================

elif page == "Reports & Alerts":

    st.markdown(
        '<div class="section-heading">Reports & Alerts</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Registered Bridges",
            len(bridges)
        )

    with col2:

        st.metric(
            "Registered Sensors",
            len(sensors)
        )

    with col3:

        st.metric(
            "Stored Readings",
            len(history)
        )

    st.divider()

    st.markdown("### System Notifications")

    st.info(
        "Engineering safety thresholds and automated structural "
        "alerts require sensor calibration and validation."
    )

    st.markdown("### Export Sensor Data")

    if not history.empty:

        export_df = history.copy()

        export_df["reading_time"] = (
            export_df["reading_time"].astype(str)
        )

        csv_data = export_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Download Sensor Readings CSV",
            data=csv_data,
            file_name="bridgeguard_sensor_readings.csv",
            mime="text/csv"
        )

        st.markdown("### Recent Sensor Records")

        st.dataframe(
            history.sort_values(
                "reading_time",
                ascending=False,
                na_position="last"
            ),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning("No sensor data available for export.")

# ============================================================
# 14. FOOTER
# ============================================================

st.divider()

st.markdown(
    f"""
    <div style="
        text-align:center;
        color:#64748B;
        font-size:11px;
        padding:10px;
    ">
        <b style="color:{NAVY};">BridgeGuard</b>
        · Intelligent Structural Health Monitoring System
        <br>
        FastAPI Backend · PostgreSQL Database · Streamlit Dashboard
    </div>
    """,
    unsafe_allow_html=True
)
