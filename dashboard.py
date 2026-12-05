
import os
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="BridgeGuard | Command Center",
    page_icon="🌉",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "https://bridgeguard-api-nw07.onrender.com"
).rstrip("/")

REFRESH_INTERVAL_MS = 10_000

NAVY = "#14243A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
LIGHT_BG = "#F4F7FB"

# =========================================================
# 2. CUSTOM CSS
# =========================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #F4F7FB;
    }

    [data-testid="stSidebar"] {
        background-color: #14243A;
    }

    [data-testid="stSidebar"] * {
        color: #FFFFFF;
    }

    .hero {
        background: linear-gradient(115deg, #14243A 0%, #1E3A5F 65%, #2563EB 100%);
        padding: 30px 34px;
        border-radius: 18px;
        margin-bottom: 24px;
        color: white;
        box-shadow: 0 8px 24px rgba(20, 36, 58, 0.14);
    }

    .hero-kicker {
        color: #9CC5FF;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        margin-bottom: 10px;
    }

    .hero-title {
        color: #FFFFFF;
        font-size: 34px;
        font-weight: 800;
        margin: 0 0 10px 0;
        line-height: 1.2;
    }

    .hero-description {
        color: #D9E5F5;
        font-size: 15px;
        margin-bottom: 20px;
        line-height: 1.6;
    }

    .hero-pill {
        display: inline-block;
        padding: 7px 12px;
        margin: 3px 6px 3px 0;
        border: 1px solid rgba(255,255,255,0.28);
        border-radius: 20px;
        color: #FFFFFF;
        font-size: 11px;
        font-weight: 600;
        background: rgba(255,255,255,0.10);
    }

    .section-heading {
        color: #14243A;
        font-size: 21px;
        font-weight: 750;
        margin-top: 12px;
        margin-bottom: 14px;
    }

    .alert-card {
        background: #FFFFFF;
        border-left: 5px solid #D97706;
        padding: 15px 18px;
        border-radius: 10px;
        margin-bottom: 10px;
        box-shadow: 0 2px 8px rgba(20,36,58,0.05);
    }

    .alert-card.danger {
        border-left-color: #DC2626;
    }

    .alert-card.success {
        border-left-color: #0D9488;
    }

    .alert-title {
        color: #14243A;
        font-weight: 750;
        font-size: 15px;
        margin-bottom: 4px;
    }

    .alert-description {
        color: #526174;
        font-size: 13px;
    }

    .small-muted {
        color: #7B8797;
        font-size: 12px;
    }

    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E6EBF2;
        padding: 17px 18px;
        border-radius: 13px;
        box-shadow: 0 2px 8px rgba(20,36,58,0.04);
    }

    div[data-testid="stMetricLabel"] {
        color: #64748B;
        font-size: 13px;
        font-weight: 600;
    }

    div[data-testid="stMetricValue"] {
        color: #14243A;
        font-weight: 750;
    }

    div[data-testid="stMetricDelta"] {
        font-size: 11px;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    footer {
        visibility: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# =========================================================
# 3. AUTOMATIC REFRESH
# =========================================================

st_autorefresh(
    interval=REFRESH_INTERVAL_MS,
    key="bridgeguard_auto_refresh"
)

# =========================================================
# 4. API FUNCTIONS
# =========================================================

def api_get(endpoint):
    """Fetch data from the BridgeGuard FastAPI backend."""

    url = f"{API_BASE_URL}{endpoint}"

    try:
        response = requests.get(url, timeout=35)
        response.raise_for_status()

        return response.json(), None

    except requests.exceptions.Timeout:
        return None, "The backend request timed out."

    except requests.exceptions.ConnectionError:
        return None, "Could not connect to the backend."

    except requests.exceptions.HTTPError as error:
        return None, f"Backend HTTP error: {error}"

    except requests.exceptions.RequestException as error:
        return None, f"API request failed: {error}"

    except ValueError:
        return None, "The backend returned invalid JSON."

def extract_records(payload):
    """Handle API responses returned as lists or wrapped objects."""

    if payload is None:
        return []

    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        for key in [
            "data",
            "items",
            "results",
            "readings",
            "sensor_data",
            "bridges",
            "sensors"
        ]:
            value = payload.get(key)

            if isinstance(value, list):
                return value

        # Handle a single record response.
        if any(
            key in payload
            for key in [
                "temperature",
                "humidity",
                "vibration",
                "reading_time",
                "created_at"
            ]
        ):
            return [payload]

    return []

@st.cache_data(ttl=5, show_spinner=False)
def load_dashboard_data():
    """Load all dashboard information from FastAPI."""

    bridges_payload, bridges_error = api_get(
        "/api/v1/bridges"
    )

    sensors_payload, sensors_error = api_get(
        "/api/v1/sensors"
    )

    readings_payload, readings_error = api_get(
        "/api/v1/sensor-data?limit=150"
    )

    errors = [
        error for error in [
            bridges_error,
            sensors_error,
            readings_error
        ]
        if error
    ]

    api_connected = (
        bridges_error is None
        and sensors_error is None
        and readings_error is None
    )

    bridges = extract_records(bridges_payload)
    sensors = extract_records(sensors_payload)
    readings = extract_records(readings_payload)

    return (
        bridges,
        sensors,
        readings,
        api_connected,
        errors
    )

# =========================================================
# 5. DATA PREPARATION
# =========================================================

def prepare_readings(records):
    """Convert API readings into a clean DataFrame."""

    columns = [
        "sensor_id",
        "reading_time",
        "temperature",
        "humidity",
        "vibration",
        "displacement"
    ]

    if not records:
        return pd.DataFrame(columns=columns)

    df = pd.DataFrame(records)

    # Strain is intentionally excluded from the dashboard.
    if "strain" in df.columns:
        df = df.drop(columns=["strain"])

    # Find the timestamp field returned by the backend.
    if "reading_time" not in df.columns:
        for candidate in [
            "recorded_at",
            "created_at",
            "timestamp",
            "date"
        ]:
            if candidate in df.columns:
                df["reading_time"] = df[candidate]
                break

    if "reading_time" not in df.columns:
        df["reading_time"] = pd.NaT

    # Add missing dashboard fields.
    for column in columns:
        if column not in df.columns:
            df[column] = None

    df["reading_time"] = pd.to_datetime(
        df["reading_time"],
        errors="coerce",
        utc=True
    )

    numeric_columns = [
        "temperature",
        "humidity",
        "vibration",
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

    return df.reset_index(drop=True)

def latest_value(df, column):
    """Get the latest available value for a column."""

    if df.empty or column not in df.columns:
        return None

    valid = df[column].dropna()

    if valid.empty:
        return None

    return valid.iloc[-1]

def format_metric(value, suffix="", decimals=2):
    if value is None or pd.isna(value):
        return "NO DATA"

    return f"{value:.{decimals}f}{suffix}"

def latest_reading_time(df):
    if df.empty or "reading_time" not in df.columns:
        return None

    valid = df["reading_time"].dropna()

    if valid.empty:
        return None

    return valid.iloc[-1]

# =========================================================
# 6. LOAD DATA
# =========================================================

(
    bridges,
    sensors,
    raw_readings,
    api_connected,
    api_errors
) = load_dashboard_data()

history = prepare_readings(raw_readings)

temperature = latest_value(history, "temperature")
humidity = latest_value(history, "humidity")
vibration = latest_value(history, "vibration")
displacement = latest_value(history, "displacement")

last_reading = latest_reading_time(history)

# =========================================================
# 7. SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown(
        """
        <div style="padding: 10px 0 20px 0;">
            <div style="font-size: 25px; font-weight: 800;">
                🌉 BridgeGuard
            </div>
            <div style="font-size: 11px; color: #B8C7D9;">
                STRUCTURAL MONITORING PLATFORM
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    page = st.radio(
        "NAVIGATION",
        [
            "Command Center",
            "Sensor Intelligence",
            "Environment",
            "Crack Detection",
            "Reports & Alerts"
        ]
    )

    st.markdown("---")

    # API status deliberately kept small.
    if api_connected:
        st.caption("● API Connected")
    else:
        st.caption("● API Connection Issue")

    st.caption("Backend")
    st.code(API_BASE_URL, language=None)

    st.markdown("---")

    st.caption("BridgeGuard | Development Build")

# =========================================================
# 8. HERO BANNER
# IMPORTANT: Keep this as ONE st.markdown call.
# Do not use st.write(), st.code(), or a code fence here.
# =========================================================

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
            A unified view of vibration, motion,
            environmental conditions and structural inspection.
        </div>

        <span class="hero-pill">ESP32-S3 SYSTEM</span>
        <span class="hero-pill">FASTAPI + POSTGRESQL</span>
        <span class="hero-pill">STRUCTURAL MONITORING</span>
    </div>
    """,
    unsafe_allow_html=True
)

# =========================================================
# 9. COMMAND CENTER
# =========================================================

def show_section_heading(title):
    st.markdown(
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True
    )

def show_alert(title, description, level="warning"):
    css_class = "alert-card"

    if level == "danger":
        css_class += " danger"
    elif level == "success":
        css_class += " success"

    st.markdown(
        f"""
        <div class="{css_class}">
            <div class="alert-title">{title}</div>
            <div class="alert-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

if page == "Command Center":

    show_section_heading("Live Sensor Readings")

    # Prominent sensor readings.
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Temperature",
            format_metric(temperature, " °C")
        )

    with c2:
        st.metric(
            "Humidity",
            format_metric(humidity, " %")
        )

    with c3:
        st.metric(
            "Vibration",
            format_metric(vibration)
        )

    with c4:
        st.metric(
            "Displacement",
            format_metric(displacement)
        )

    st.markdown("")

    # Summary cards.
    show_section_heading("System Overview")

    s1, s2, s3 = st.columns(3)

    with s1:
        st.metric("Registered Bridges", len(bridges))

    with s2:
        st.metric("Registered Sensors", len(sensors))

    with s3:
        st.metric("Available Readings", len(history))

    st.markdown("")

    # Alerts.
    show_section_heading("Alerts & Notifications")

    if not api_connected:
        show_alert(
            "Backend Connection Issue",
            "One or more API endpoints could not be reached. "
            "Check the backend service and its database connection.",
            "danger"
        )

    if history.empty:
        show_alert(
            "No Sensor Readings Available",
            "The API did not return sensor records. "
            "No simulated readings are being displayed.",
            "warning"
        )

    elif last_reading is not None:
        now = pd.Timestamp.now(tz="UTC")
        age_seconds = (now - last_reading).total_seconds()

        if age_seconds > 60:
            show_alert(
                "Sensor Data May Be Outdated",
                f"The latest available reading is approximately "
                f"{int(age_seconds)} seconds old.",
                "warning"
            )
        else:
            show_alert(
                "Sensor Data Received",
                "The API has returned a recent sensor reading.",
                "success"
            )

    show_alert(
        "Camera Integration Pending",
        "OV5640 camera integration and AI-based crack detection "
        "are still under development.",
        "warning"
    )

    st.markdown("")

    # Charts.
    show_section_heading("Sensor Trends")

    chart1, chart2 = st.columns(2)

    with chart1:
        st.markdown("**Temperature History**")

        if not history.empty and history["temperature"].notna().any():
            chart_data = history.dropna(
                subset=["temperature"]
            )

            fig = px.line(
                chart_data,
                x="reading_time",
                y="temperature",
                markers=True,
                labels={
                    "reading_time": "Time",
                    "temperature": "Temperature (°C)"
                }
            )

            fig.update_layout(
                height=310,
                margin=dict(l=10, r=10, t=20, b=10),
                plot_bgcolor="white",
                paper_bgcolor="white"
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("Temperature history is not available.")

    with chart2:
        st.markdown("**Vibration History**")

        if not history.empty and history["vibration"].notna().any():
            chart_data = history.dropna(
                subset=["vibration"]
            )

            fig = px.line(
                chart_data,
                x="reading_time",
                y="vibration",
                markers=True,
                labels={
                    "reading_time": "Time",
                    "vibration": "Vibration (API units)"
                }
            )

            fig.update_layout(
                height=310,
                margin=dict(l=10, r=10, t=20, b=10),
                plot_bgcolor="white",
                paper_bgcolor="white"
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("Vibration history is not available.")

    # Bridge information.
    show_section_heading("Bridge Information")

    if bridges:
        bridge_df = pd.DataFrame(bridges)
        st.dataframe(
            bridge_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No bridge records were returned by the API.")

# =========================================================
# 10. SENSOR INTELLIGENCE
# =========================================================

elif page == "Sensor Intelligence":

    show_section_heading("Sensor Intelligence")

    st.caption(
        "Historical readings received from the BridgeGuard API."
    )

    channel = st.selectbox(
        "Select Sensor Channel",
        [
            "temperature",
            "humidity",
            "vibration",
            "displacement"
        ]
    )

    channel_labels = {
        "temperature": "Temperature (°C)",
        "humidity": "Humidity (%)",
        "vibration": "Vibration (API units)",
        "displacement": "Displacement (API units)"
    }

    if not history.empty and history[channel].notna().any():

        chart_data = history.dropna(
            subset=[channel]
        )

        fig = px.line(
            chart_data,
            x="reading_time",
            y=channel,
            markers=True,
            title=channel_labels[channel],
            labels={
                "reading_time": "Time",
                channel: channel_labels[channel]
            }
        )

        fig.update_layout(
            height=430,
            plot_bgcolor="white",
            paper_bgcolor="white"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.markdown("**Reading History**")

        st.dataframe(
            chart_data[
                ["reading_time", channel]
            ].sort_values(
                "reading_time",
                ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            f"No {channel} readings are currently available."
        )

    st.markdown("---")
    show_section_heading("Registered Sensors")

    if sensors:
        st.dataframe(
            pd.DataFrame(sensors),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No sensor records are available.")

# =========================================================
# 11. ENVIRONMENT
# =========================================================

elif page == "Environment":

    show_section_heading("Environmental Monitoring")

    e1, e2 = st.columns(2)

    with e1:
        st.metric(
            "Temperature",
            format_metric(temperature, " °C")
        )

    with e2:
        st.metric(
            "Humidity",
            format_metric(humidity, " %")
        )

    if not history.empty:
        st.markdown("**Environmental History**")

        environment_columns = [
            "reading_time",
            "temperature",
            "humidity"
        ]

        environment_data = history[
            environment_columns
        ].dropna(
            how="all",
            subset=["temperature", "humidity"]
        )

        if not environment_data.empty:
            st.dataframe(
                environment_data.sort_values(
                    "reading_time",
                    ascending=False
                ),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No environmental readings are available.")

    else:
        st.info("Waiting for environmental sensor readings.")

# =========================================================
# 12. CRACK DETECTION
# =========================================================

elif page == "Crack Detection":

    show_section_heading("AI-Based Crack Detection")

    st.info(
        "Camera integration is currently pending."
    )

    st.markdown(
        """
        **Planned camera and AI pipeline**

        1. OV5640 camera captures bridge surface images.
        2. Images are transferred to the backend.
        3. Python-based computer vision processes the images.
        4. The AI model identifies possible cracks.
        5. Crack severity classification is displayed here.
        """
    )

    st.markdown("---")

    st.metric(
        "Camera Integration",
        "Pending"
    )

    st.metric(
        "AI Crack Classification",
        "Pending"
    )

# =========================================================
# 13. REPORTS & ALERTS
# =========================================================

elif page == "Reports & Alerts":

    show_section_heading("Reports & Alerts")

    st.caption(
        "API connection information is available in the sidebar."
    )

    if api_errors:
        for error in api_errors:
            show_alert(
                "API Error",
                error,
                "danger"
            )
    else:
        show_alert(
            "API Requests Successful",
            "The dashboard successfully retrieved data from all configured endpoints.",
            "success"
        )

    st.markdown("---")

    show_section_heading("Sensor Data Export")

    if not history.empty:

        export_df = history.copy()

        # Ensure strain is never included in exported data.
        if "strain" in export_df.columns:
            export_df = export_df.drop(
                columns=["strain"]
            )

        csv_data = export_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Sensor History CSV",
            data=csv_data,
            file_name="bridgeguard_sensor_history.csv",
            mime="text/csv"
        )

        st.dataframe(
            export_df.sort_values(
                "reading_time",
                ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("There is no sensor history available to export.")

# =========================================================
# 14. FOOTER
# =========================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#7B8797;
        font-size:12px;
        padding:10px;
    ">
        BridgeGuard | Intelligent Structural Health Monitoring
        <br>
        ESP32-S3 · FastAPI · PostgreSQL · Streamlit
    </div>
    """,
    unsafe_allow_html=True
)
