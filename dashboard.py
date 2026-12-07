import os
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import streamlit.components.v1 as components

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

REFRESH_INTERVAL_MS = 10000

NAVY = "#14243A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"


# =========================================================
# 2. DASHBOARD CSS
# =========================================================

st.markdown(
    """
    <style>
    .stApp {
        background: #F4F7FB;
    }

    [data-testid="stSidebar"] {
        background: #14243A;
    }

    [data-testid="stSidebar"] * {
        color: white;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    .section-heading {
        color: #14243A;
        font-size: 21px;
        font-weight: 750;
        margin-top: 15px;
        margin-bottom: 15px;
    }

    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #E6EBF2;
        padding: 17px;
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

    .alert-card {
        background: white;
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

    footer {
        visibility: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# =========================================================
# 3. AUTO REFRESH
# =========================================================

st_autorefresh(
    interval=REFRESH_INTERVAL_MS,
    key="bridgeguard_refresh"
)


# =========================================================
# 4. HERO BANNER
# =========================================================

hero_html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">

<style>
* {
    box-sizing: border-box;
}

html, body {
    margin: 0;
    padding: 0;
    font-family: Arial, Helvetica, sans-serif;
    background: transparent;
}

.hero {
    width: 100%;
    min-height: 205px;
    padding: 27px 32px;
    border-radius: 17px;
    background: linear-gradient(
        115deg,
        #14243A 0%,
        #1E3A5F 65%,
        #2563EB 100%
    );
    color: white;
    box-shadow: 0 8px 24px rgba(20,36,58,0.14);
}

.kicker {
    color: #9CC5FF;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    margin-bottom: 12px;
}

h1 {
    color: #FFFFFF;
    font-size: 34px;
    font-weight: 800;
    margin: 0 0 10px 0;
    line-height: 1.2;
}

.description {
    color: #D9E5F5;
    font-size: 14px;
    line-height: 1.6;
    margin: 0 0 18px 0;
}

.pill {
    display: inline-block;
    padding: 7px 12px;
    margin: 3px 6px 3px 0;
    border: 1px solid rgba(255,255,255,0.28);
    border-radius: 20px;
    color: #FFFFFF;
    font-size: 10px;
    font-weight: 700;
    background: rgba(255,255,255,0.10);
}

@media (max-width: 600px) {
    .hero {
        padding: 23px 20px;
    }

    h1 {
        font-size: 27px;
    }

    .pill {
        margin-bottom: 5px;
    }
}
</style>
</head>

<body>
    <div class="hero">
        <div class="kicker">
            INTELLIGENT STRUCTURAL HEALTH MONITORING
        </div>

        <h1>BridgeGuard Command Center</h1>

        <p class="description">
            A unified view of vibration, motion,
            environmental conditions and structural inspection.
        </p>

        <span class="pill">ESP32-S3 SYSTEM</span>
        <span class="pill">FASTAPI + POSTGRESQL</span>
        <span class="pill">STRUCTURAL MONITORING</span>
    </div>
</body>
</html>
"""

components.html(
    hero_html,
    height=225,
    scrolling=False
)


# =========================================================
# 5. API FUNCTIONS
# =========================================================

def api_get(endpoint):
    try:
        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            timeout=35
        )
        response.raise_for_status()
        return response.json(), None

    except requests.exceptions.Timeout:
        return None, "Backend request timed out."

    except requests.exceptions.ConnectionError:
        return None, "Could not connect to backend."

    except requests.exceptions.HTTPError as error:
        return None, f"HTTP error: {error}"

    except requests.exceptions.RequestException as error:
        return None, f"API error: {error}"

    except ValueError:
        return None, "Invalid JSON returned by backend."


def extract_records(payload):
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
    bridges_data, bridges_error = api_get("/api/v1/bridges")
    sensors_data, sensors_error = api_get("/api/v1/sensors")
    readings_data, readings_error = api_get(
        "/api/v1/sensor-data?limit=150"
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

    connected = (
        bridges_error is None
        and sensors_error is None
        and readings_error is None
    )

    return (
        extract_records(bridges_data),
        extract_records(sensors_data),
        extract_records(readings_data),
        connected,
        errors
    )


# =========================================================
# 6. DATA PREPARATION
# =========================================================

def prepare_readings(records):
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

    # Strain is intentionally excluded from this dashboard.
    if "strain" in df.columns:
        df.drop(columns=["strain"], inplace=True)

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

    for column in columns:
        if column not in df.columns:
            df[column] = None

    df["reading_time"] = pd.to_datetime(
        df["reading_time"],
        errors="coerce",
        utc=True
    )

    for column in [
        "temperature",
        "humidity",
        "vibration",
        "displacement"
    ]:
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
    if df.empty or column not in df.columns:
        return None

    values = df[column].dropna()

    if values.empty:
        return None

    return values.iloc[-1]


def format_metric(value, suffix="", decimals=2):
    if value is None or pd.isna(value):
        return "NO DATA"

    return f"{value:.{decimals}f}{suffix}"


def section(title):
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


# =========================================================
# 7. LOAD BACKEND DATA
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


# =========================================================
# 8. SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown(
        """
        <div style="padding:10px 0 20px 0;">
            <div style="font-size:25px;font-weight:800;">
                🌉 BridgeGuard
            </div>
            <div style="font-size:10px;color:#B8C7D9;">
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
            "Risk Prediction",
            "Crack Detection",
            "Reports & Alerts"
        ]
    )

    st.markdown("---")

    if api_connected:
        st.caption("● API Connected")
    else:
        st.caption("● API Connection Issue")

    st.caption("Backend URL")
    st.code(API_BASE_URL, language=None)

    st.markdown("---")
    st.caption("BridgeGuard Development Build")


# =========================================================
# 9. COMMAND CENTER
# =========================================================

if page == "Command Center":

    section("Live Sensor Readings")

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

    section("System Overview")

    s1, s2, s3 = st.columns(3)

    with s1:
        st.metric("Registered Bridges", len(bridges))

    with s2:
        st.metric("Registered Sensors", len(sensors))

    with s3:
        st.metric("Available Readings", len(history))

    section("Alerts & Notifications")

    if not api_connected:
        show_alert(
            "Backend Connection Issue",
            "One or more API endpoints could not be reached.",
            "danger"
        )

    if history.empty:
        show_alert(
            "No Sensor Readings Available",
            "The API did not return sensor records. "
            "No simulated readings are displayed.",
            "warning"
        )
    else:
        valid_times = history["reading_time"].dropna()

        if not valid_times.empty:
            last_reading = valid_times.iloc[-1]
            age_seconds = (
                pd.Timestamp.now(tz="UTC") - last_reading
            ).total_seconds()

            if age_seconds > 60:
                show_alert(
                    "Sensor Data May Be Outdated",
                    f"The latest reading is approximately "
                    f"{int(age_seconds)} seconds old.",
                    "warning"
                )
            else:
                show_alert(
                    "Sensor Data Received",
                    "The API returned a recent sensor reading.",
                    "success"
                )

    show_alert(
        "Camera Integration Pending",
        "OV5640 camera integration and AI crack detection "
        "are still under development.",
        "warning"
    )

    section("Sensor Trends")

    chart1, chart2 = st.columns(2)

    with chart1:
        st.markdown("**Temperature History**")

        if (
            not history.empty
            and history["temperature"].notna().any()
        ):
            chart_data = history.dropna(
                subset=["temperature", "reading_time"]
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
                plot_bgcolor="white",
                paper_bgcolor="white"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )
        else:
            st.info("Temperature history is not available.")

    with chart2:
        st.markdown("**Vibration History**")

        if (
            not history.empty
            and history["vibration"].notna().any()
        ):
            chart_data = history.dropna(
                subset=["vibration", "reading_time"]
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
                plot_bgcolor="white",
                paper_bgcolor="white"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )
        else:
            st.info("Vibration history is not available.")

    section("Bridge Information")

    if bridges:
        st.dataframe(
            pd.DataFrame(bridges),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No bridge records returned by the API.")


# =========================================================
# 10. SENSOR INTELLIGENCE
# =========================================================

elif page == "Sensor Intelligence":

    section("Sensor Intelligence")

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

    labels = {
        "temperature": "Temperature (°C)",
        "humidity": "Humidity (%)",
        "vibration": "Vibration (API units)",
        "displacement": "Displacement (API units)"
    }

    if (
        not history.empty
        and history[channel].notna().any()
    ):
        chart_data = history.dropna(
            subset=[channel, "reading_time"]
        )

        fig = px.line(
            chart_data,
            x="reading_time",
            y=channel,
            markers=True,
            title=labels[channel],
            labels={
                "reading_time": "Time",
                channel: labels[channel]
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

    section("Registered Sensors")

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

    section("Environmental Monitoring")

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

        section("Environmental History")

        environment_data = history[
            ["reading_time", "temperature", "humidity"]
        ].dropna(
            subset=["temperature", "humidity"],
            how="all"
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
# 12. RISK PREDICTION
# =========================================================

elif page == "Risk Prediction":

    section("Structural Risk Prediction")

    st.caption(
        "Monitor structural and environmental sensor inputs "
        "and view the readiness of the BridgeGuard risk engine."
    )

    # Count how many of the four sensor channels contain data.
    risk_channels = [
        "temperature",
        "humidity",
        "vibration",
        "displacement"
    ]

    available_sensor_inputs = sum(
        1
        for channel_name in risk_channels
        if (
            not history.empty
            and history[channel_name].notna().any()
        )
    )

    # -----------------------------------------------------
    # PREDICTION SYSTEM OVERVIEW
    # -----------------------------------------------------

    section("Prediction System Overview")

    r1, r2, r3, r4 = st.columns(4)

    with r1:
        st.metric(
            "Overall Risk Level",
            "NOT EVALUATED"
        )

    with r2:
        st.metric(
            "Prediction Model",
            "Integration Pending"
        )

    with r3:
        # Three physical sensor modules are installed in the design.
        # This is a hardware count, not a live connectivity check.
        st.metric(
            "Physical Sensors",
            "3/3",
            help="MPU6050, Piezo SM111 and DHT22. This is the configured hardware count."
        )

    with r4:
        st.metric(
            "Available Sensor Inputs",
            f"{available_sensor_inputs}/4",
            help="Four measurement channels: vibration, temperature, humidity and displacement."
        )

    st.info(
        "The risk prediction model has not yet been connected. "
        "This page currently displays sensor input availability, "
        "not a calculated structural risk score."
    )

    # -----------------------------------------------------
    # SENSOR PARAMETERS
    # -----------------------------------------------------

    section("Sensor Hardware and Measurement Inputs")

    st.caption(
        "BridgeGuard uses 3 physical sensor modules to provide 4 measurement inputs. "
        "The OV5640 camera is a separate visual-inspection component and is not counted as a sensor input here."
    )

    hardware_col1, hardware_col2, hardware_col3 = st.columns(3)

    with hardware_col1:
        st.metric("MPU6050", "Motion / Acceleration")

    with hardware_col2:
        st.metric("Piezo SM111", "Vibration")

    with hardware_col3:
        st.metric("DHT22", "Temperature + Humidity")

    section("Sensor Parameters for Risk Analysis")

    p1, p2, p3, p4 = st.columns(4)

    with p1:
        st.metric(
            "Temperature",
            format_metric(temperature, " °C")
        )

    with p2:
        st.metric(
            "Humidity",
            format_metric(humidity, " %")
        )

    with p3:
        st.metric(
            "Vibration",
            format_metric(vibration)
        )

    with p4:
        st.metric(
            "Displacement",
            format_metric(displacement)
        )

    # -----------------------------------------------------
    # INPUT AVAILABILITY
    # -----------------------------------------------------

    section("Prediction Input Status")

    parameters = {
        "Temperature": temperature,
        "Humidity": humidity,
        "Vibration": vibration,
        "Displacement": displacement
    }

    for parameter, value in parameters.items():

        if value is not None and not pd.isna(value):
            st.success(
                f"{parameter}: Sensor data available"
            )
        else:
            st.warning(
                f"{parameter}: Waiting for sensor data"
            )

    # -----------------------------------------------------
    # RISK ANALYSIS MODULES
    # -----------------------------------------------------

    section("Risk Analysis Modules")

    risk1, risk2 = st.columns(2)

    with risk1:
        st.markdown("**Structural Risk Assessment**")

        st.info(
            "Planned analysis of vibration and displacement "
            "patterns to identify potential structural anomalies."
        )

        st.metric(
            "Structural Risk Classification",
            "PENDING"
        )

    with risk2:
        st.markdown("**Environmental Risk Assessment**")

        st.info(
            "Planned analysis of temperature and humidity "
            "variations to identify environmental risk conditions."
        )

        st.metric(
            "Environmental Risk Classification",
            "PENDING"
        )

    # -----------------------------------------------------
    # PREDICTION PIPELINE
    # -----------------------------------------------------

    section("AI-Based Risk Prediction")

    show_alert(
        "Prediction Engine Under Development",
        "A validated machine-learning model or calibrated "
        "engineering thresholds are required before risk levels "
        "can be calculated. No artificial risk score is displayed.",
        "warning"
    )

    st.markdown("### Planned Prediction Pipeline")

    st.markdown(
        """
        1. Collect real-time sensor readings from ESP32-S3.
        2. Retrieve historical readings from PostgreSQL.
        3. Perform data preprocessing and feature extraction.
        4. Apply a trained and validated Machine Learning model.
        5. Classify structural risk into appropriate severity levels.
        6. Generate risk alerts and display prediction results.
        """
    )

    st.caption(
        "BridgeGuard Risk Prediction Engine | Development Build"
    )


# =========================================================
# 13. CRACK DETECTION
# =========================================================

elif page == "Crack Detection":

    section("AI-Based Crack Detection")

    st.info("Camera integration is currently pending.")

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

    c1, c2 = st.columns(2)

    with c1:
        st.metric("Camera Integration", "Pending")

    with c2:
        st.metric("AI Crack Classification", "Pending")


# =========================================================
# 14. REPORTS & ALERTS
# =========================================================

elif page == "Reports & Alerts":

    section("Reports & Alerts")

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
            "The dashboard retrieved data from all configured endpoints.",
            "success"
        )

    section("Sensor Data Export")

    if not history.empty:

        export_df = history.copy()

        if "strain" in export_df.columns:
            export_df.drop(
                columns=["strain"],
                inplace=True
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
        st.info(
            "There is no sensor history available to export."
        )


# =========================================================
# 15. FOOTER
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
