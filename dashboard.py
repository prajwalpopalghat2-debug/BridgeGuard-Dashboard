
import os
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
    initial_sidebar_state="expanded",
)

API_BASE_URL = os.getenv(
    "BRIDGEGUARD_API_URL",
    "https://bridgeguard-api-nw07.onrender.com",
).rstrip("/")

REFRESH_INTERVAL_MS = 10_000

NAVY = "#14243A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
MUTED = "#64748B"

# ============================================================
# 2. PREMIUM DASHBOARD CSS
# ============================================================

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background: #F4F7FB;
    }}

    [data-testid="stSidebar"] {{
        background: {NAVY};
    }}

    [data-testid="stSidebar"] * {{
        color: #F8FAFC !important;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label {{
        padding: 8px 10px;
        border-radius: 8px;
    }}

    .hero {{
        background: linear-gradient(120deg, #14243A 0%, #1E3A5F 65%, #2563EB 100%);
        padding: 30px 34px;
        border-radius: 18px;
        color: white;
        margin: 4px 0 24px 0;
        box-shadow: 0 10px 28px rgba(20, 36, 58, 0.14);
    }}

    .hero .kicker {{
        color: #93C5FD;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        margin-bottom: 10px;
    }}

    .hero h1 {{
        color: white !important;
        font-size: 34px;
        line-height: 1.2;
        font-weight: 800;
        margin: 0 0 10px 0;
    }}

    .hero p {{
        color: #DBEAFE !important;
        font-size: 14px;
        margin: 0 0 20px 0;
    }}

    .pill {{
        display: inline-block;
        color: white;
        background: rgba(255,255,255,0.13);
        border: 1px solid rgba(255,255,255,0.22);
        border-radius: 30px;
        padding: 7px 12px;
        margin: 3px 5px 0 0;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.5px;
    }}

    .section-heading {{
        color: {NAVY};
        font-size: 19px;
        font-weight: 800;
        margin: 12px 0 12px 0;
    }}

    .small-note {{
        color: {MUTED};
        font-size: 12px;
    }}

    div[data-testid="stMetric"] {{
        background: white;
        border: 1px solid #E5EAF1;
        padding: 17px 18px;
        border-radius: 14px;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
    }}

    div[data-testid="stMetricLabel"] {{
        color: #64748B;
        font-weight: 600;
    }}

    div[data-testid="stMetricValue"] {{
        color: {NAVY};
        font-weight: 800;
    }}

    div[data-testid="stMetricDelta"] {{
        font-size: 11px;
    }}

    .status-card {{
        background: white;
        border: 1px solid #E5EAF1;
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 12px;
    }}

    .status-title {{
        color: {NAVY};
        font-size: 13px;
        font-weight: 700;
        margin-bottom: 5px;
    }}

    .status-value {{
        color: #475569;
        font-size: 12px;
    }}

    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
    }}

    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px 8px 0 0;
    }}

    footer {{
        visibility: hidden;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# 3. API FUNCTIONS
# ============================================================

def api_get(endpoint, params=None):
    """Request data from the BridgeGuard FastAPI backend."""
    url = f"{API_BASE_URL}{endpoint}"

    try:
        response = requests.get(
            url,
            params=params,
            timeout=35,
        )
        response.raise_for_status()
        return response.json(), None

    except requests.exceptions.Timeout:
        return None, "The API request timed out. The backend may be waking up."

    except requests.exceptions.ConnectionError:
        return None, "Could not connect to the BridgeGuard API."

    except requests.exceptions.HTTPError as exc:
        return None, f"API returned an HTTP error: {exc}"

    except requests.exceptions.RequestException as exc:
        return None, f"API request failed: {exc}"

    except ValueError:
        return None, "The API returned a response that was not valid JSON."

def extract_records(payload):
    """Accept either a direct list or a common wrapped API response."""
    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        for key in ("data", "items", "results", "readings", "bridges", "sensors"):
            value = payload.get(key)
            if isinstance(value, list):
                return value

    return []

@st.cache_data(ttl=5, show_spinner=False)
def load_dashboard_data():
    bridges_json, bridges_error = api_get("/api/v1/bridges")
    sensors_json, sensors_error = api_get("/api/v1/sensors")
    readings_json, readings_error = api_get(
        "/api/v1/sensor-data",
        params={"limit": 150},
    )

    errors = [
        error
        for error in (bridges_error, sensors_error, readings_error)
        if error
    ]

    bridges = extract_records(bridges_json) if bridges_json is not None else []
    sensors = extract_records(sensors_json) if sensors_json is not None else []
    readings = extract_records(readings_json) if readings_json is not None else []

    return bridges, sensors, readings, errors

# ============================================================
# 4. DATA PREPARATION
# ============================================================

def prepare_readings(records):
    """Convert API readings into a safe pandas DataFrame."""
    df = pd.DataFrame(records)

    expected_columns = [
        "sensor_id",
        "reading_time",
        "temperature",
        "humidity",
        "vibration",
        "strain",
        "displacement",
    ]

    for column in expected_columns:
        if column not in df.columns:
            df[column] = pd.NA

    if not df.empty:
        df["reading_time"] = pd.to_datetime(
            df["reading_time"],
            errors="coerce",
            utc=True,
        )

        numeric_columns = [
            "temperature",
            "humidity",
            "vibration",
            "strain",
            "displacement",
        ]

        for column in numeric_columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

        df = df.sort_values(
            "reading_time",
            ascending=True,
            na_position="last",
        )

    return df

def latest_value(df, column):
    """Return the latest available numeric value, or None."""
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
        st.metric(label, f"{value:.2f}{unit}")

def chart_or_empty(df, x, y, title, y_label=None):
    chart_data = df.dropna(subset=[x, y]).copy()

    if chart_data.empty:
        st.info(f"No recorded {y_label or y} readings are available yet.")
        return

    fig = px.line(
        chart_data,
        x=x,
        y=y,
        markers=True,
        title=title,
    )

    fig.update_traces(
        line=dict(color=BLUE, width=3),
        marker=dict(size=6),
    )

    fig.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=55, b=10),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=NAVY),
        xaxis_title="Reading time",
        yaxis_title=y_label or y,
        hovermode="x unified",
    )

    st.plotly_chart(fig, use_container_width=True)

# ============================================================
# 5. LOAD DATA AND AUTO REFRESH
# ============================================================

st_autorefresh(
    interval=REFRESH_INTERVAL_MS,
    key="bridgeguard_auto_refresh",
)

with st.spinner("Connecting to BridgeGuard API..."):
    bridges, sensors, raw_readings, api_errors = load_dashboard_data()

history = prepare_readings(raw_readings)

api_connected = len(api_errors) == 0

# ============================================================
# 6. SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown(
        """
        <div style="padding: 8px 4px 22px 4px;">
            <div style="font-size: 27px; font-weight: 800;">
                🌉 BridgeGuard
            </div>
            <div style="font-size: 11px; color: #CBD5E1;">
                STRUCTURAL MONITORING PLATFORM
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Navigation")

    page = st.radio(
        "Select dashboard section",
        [
            "Command Center",
            "Sensor Intelligence",
            "Environment",
            "Crack Detection",
            "Reports & Alerts",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.divider()

    if api_connected:
        st.caption("● Backend API: Connected")
    else:
        st.caption("● Backend API: Disconnected")

    st.caption("Refresh interval: 10 seconds")
    st.caption("Automatic refresh: every 10 seconds")
    st.caption("Backend:")
    st.code(API_BASE_URL, language=None)

# ============================================================
# 7. HERO BANNER
# IMPORTANT: unsafe_allow_html=True IS REQUIRED HERE.
# ============================================================

# ============================================================
# 7. BRIDGEGUARD HERO BANNER - NATIVE STREAMLIT
# ============================================================

st.markdown(
    """
    <style>
    .hero-box {
        background: linear-gradient(120deg, #14243A, #1E3A5F, #2563EB);
        padding: 30px;
        border-radius: 16px;
        margin-bottom: 24px;
    }

    .hero-kicker {
        color: #93C5FD;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
    }

    .hero-title {
        color: white;
        font-size: 34px;
        font-weight: 800;
        margin: 8px 0;
    }

    .hero-description {
        color: #DBEAFE;
        font-size: 14px;
        margin-bottom: 15px;
    }

    .hero-tag {
        display: inline-block;
        background: rgba(255,255,255,0.15);
        color: white;
        border: 1px solid rgba(255,255,255,0.25);
        border-radius: 20px;
        padding: 6px 12px;
        margin: 3px;
        font-size: 10px;
    }
    </style>

    <div class="hero-box">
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
        <span class="hero-tag">ESP32-S3 SYSTEM</span>
        <span class="hero-tag">FASTAPI + POSTGRESQL</span>
        <span class="hero-tag">10 SECOND REFRESH</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# 8. GLOBAL API STATUS
# ============================================================

if api_errors:
    for error in api_errors:
        st.warning(error)

if not api_connected:
    st.info(
        "The dashboard cannot currently retrieve all data from the API. "
        "The page will continue to refresh automatically."
    )

# ============================================================
# 9. COMMAND CENTER
# ============================================================


# ============================================================
# 9. COMMAND CENTER - MAIN OVERVIEW
# ============================================================

if page == "Command Center":

    st.subheader("Bridge Health Overview")

    # Latest sensor values
    temperature = latest_value(history, "temperature")
    humidity = latest_value(history, "humidity")
    vibration = latest_value(history, "vibration")
    strain = latest_value(history, "strain")
    displacement = latest_value(history, "displacement")

    # Large sensor reading cards
    st.markdown("### Live Sensor Readings")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        display_metric("Temperature", temperature, " °C")

    with c2:
        display_metric("Humidity", humidity, " %")

    with c3:
        display_metric("Vibration", vibration)

    with c4:
        display_metric("Strain", strain)

    c5, c6, c7, c8 = st.columns(4)

    with c5:
        display_metric("Displacement", displacement)

    with c6:
        st.metric("Registered Bridges", len(bridges))

    with c7:
        st.metric("Registered Sensors", len(sensors))

    with c8:
        st.metric("Total Readings", len(history))

    st.divider()

    # Alerts section
    st.markdown("### System Alerts")

    alerts = []

    if not api_connected:
        alerts.append(("API CONNECTION ISSUE",
                       "The dashboard could not retrieve all backend data."))

    if history.empty:
        alerts.append(("NO SENSOR READINGS",
                       "Waiting for sensor readings from the ESP32-S3."))

    if not history.empty:
        latest_time = history["reading_time"].dropna()

        if latest_time.empty:
            alerts.append(("READING TIME UNAVAILABLE",
                           "The API readings do not contain valid timestamps."))
        else:
            latest_timestamp = latest_time.max()
            current_time = pd.Timestamp.now(tz="UTC")

            age_seconds = (
                current_time - latest_timestamp
            ).total_seconds()

            if age_seconds > 60:
                alerts.append(("NO RECENT SENSOR DATA",
                               "The latest stored reading is more than 60 seconds old."))

    alerts.append(("CAMERA INTEGRATION PENDING",
                   "OV5640 image capture and AI crack detection are not connected yet."))

    # Large alert summary
    alert_col1, alert_col2 = st.columns([1, 3])

    with alert_col1:
        st.metric("System Notices", len(alerts))

    with alert_col2:
        st.caption(
            "Software and connection notices. "
            "These are not engineering safety warnings."
        )

    for alert_title, alert_message in alerts:
        st.warning(f"**{alert_title}** — {alert_message}")

    if not alerts:
        st.success("No software or connection notices.")

    st.divider()

    # Trend charts
    st.markdown("### Sensor Performance Trends")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        chart_or_empty(
            history,
            "reading_time",
            "temperature",
            "Temperature Monitoring",
            "Temperature (°C)",
        )

    with chart_col2:
        chart_or_empty(
            history,
            "reading_time",
            "vibration",
            "Vibration Monitoring",
            "Vibration (API units)",
        )

    st.divider()

    st.markdown("### Bridge Information")

    if bridges:
        st.dataframe(
            pd.DataFrame(bridges),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No bridge information is currently available.")

# ============================================================
# 10. SENSOR INTELLIGENCE
# ============================================================

elif page == "Sensor Intelligence":

    st.markdown(
        '<div class="section-heading">Sensor Intelligence</div>',
        unsafe_allow_html=True,
    )

    if sensors:
        st.markdown("#### Registered Sensor Inventory")

        st.dataframe(
            pd.DataFrame(sensors),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No sensor inventory records are available.")

    st.markdown("#### Sensor Reading Analysis")

    available_channels = [
        column
        for column in [
            "temperature",
            "humidity",
            "vibration",
            "strain",
            "displacement",
        ]
        if column in history.columns and history[column].notna().any()
    ]

    if history.empty or not available_channels:
        st.info(
            "Sensor analysis will appear when the API contains "
            "readings for the available channels."
        )
    else:
        selected_channel = st.selectbox(
            "Choose a sensor channel",
            available_channels,
        )

        chart_or_empty(
            history,
            "reading_time",
            selected_channel,
            f"{selected_channel.title()} Analysis",
            selected_channel.title(),
        )

        st.markdown("#### Reading Records")

        st.dataframe(
            history.sort_values(
                "reading_time",
                ascending=False,
                na_position="last",
            ),
            use_container_width=True,
            hide_index=True,
        )

# ============================================================
# 11. ENVIRONMENT
# ============================================================

elif page == "Environment":

    st.markdown(
        '<div class="section-heading">Environmental Monitoring</div>',
        unsafe_allow_html=True,
    )

    temperature = latest_value(history, "temperature")
    humidity = latest_value(history, "humidity")

    col1, col2 = st.columns(2)

    with col1:
        display_metric("Latest Temperature", temperature, " °C")

    with col2:
        display_metric("Latest Humidity", humidity, " %")

    st.markdown("#### Environmental Trends")

    left, right = st.columns(2)

    with left:
        chart_or_empty(
            history,
            "reading_time",
            "temperature",
            "Temperature Trend",
            "Temperature (°C)",
        )

    with right:
        chart_or_empty(
            history,
            "reading_time",
            "humidity",
            "Humidity Trend",
            "Humidity (%)",
        )

    st.caption(
        "Environmental readings are displayed from the API. "
        "No environmental risk prediction model is being presented here."
    )

# ============================================================
# 12. CRACK DETECTION
# ============================================================

elif page == "Crack Detection":

    st.markdown(
        '<div class="section-heading">AI Crack Detection</div>',
        unsafe_allow_html=True,
    )

    st.info(
        "Camera and AI integration is pending. "
        "The OV5640 image-capture pipeline and crack-classification "
        "model are not connected to the dashboard yet."
    )

    st.markdown("#### Planned Inspection Pipeline")

    pipeline = [
        ("01", "Image Capture", "OV5640 camera module"),
        ("02", "Image Transfer", "ESP32-S3 to FastAPI"),
        ("03", "Image Processing", "Python image-processing pipeline"),
        ("04", "Crack Classification", "AI/ML severity classification"),
        ("05", "Inspection Result", "Store and display inspection records"),
    ]

    for number, title, description in pipeline:
        st.markdown(
            f"""
            <div class="status-card">
                <div class="status-title">
                    {number} · {title}
                </div>
                <div class="status-value">{description}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption(
        "No crack image, severity, or AI prediction is fabricated or "
        "displayed as a real inspection result."
    )

# ============================================================
# 13. REPORTS & ALERTS
# ============================================================

elif page == "Reports & Alerts":

    st.markdown(
        '<div class="section-heading">Reports & Alerts</div>',
        unsafe_allow_html=True,
    )

    st.markdown("#### System Status")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "API Status",
            "Connected" if api_connected else "Unavailable",
        )

    with col2:
        st.metric("Reading Records", len(history))

    with col3:
        st.metric("Registered Bridges", len(bridges))

    st.markdown("#### Alert Status")

    st.info(
        "Automated structural warning thresholds and alert generation "
        "have not yet been validated and connected. This section does "
        "not generate engineering safety alerts."
    )

    st.markdown("#### Download Sensor Data")

    if history.empty:
        st.warning("No sensor records are available to export.")
    else:
        export_df = history.copy()

        if "reading_time" in export_df.columns:
            export_df["reading_time"] = export_df[
                "reading_time"
            ].astype(str)

        csv_data = export_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Sensor Readings (CSV)",
            data=csv_data,
            file_name="bridgeguard_sensor_readings.csv",
            mime="text/csv",
        )

        st.markdown("#### Recent API Records")

        st.dataframe(
            history.sort_values(
                "reading_time",
                ascending=False,
                na_position="last",
            ),
            use_container_width=True,
            hide_index=True,
        )

# ============================================================
# 14. FOOTER
# ============================================================

st.divider()

st.markdown(
    f"""
    <div style="text-align:center; color:#64748B; font-size:11px;
                padding:8px 0 18px 0;">
        <b style="color:{NAVY};">BridgeGuard</b>
        · Intelligent Structural Health Monitoring System
        <br>
        FastAPI Backend · PostgreSQL Database · Streamlit Dashboard
        <br>
        Dashboard refresh interval: 10 seconds
    </div>
    """,
    unsafe_allow_html=True,
)
