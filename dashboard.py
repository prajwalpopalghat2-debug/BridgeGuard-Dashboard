import os
import math
from html import escape
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
    /* Fixed light content surfaces: do not inherit a visitor's dark text palette. */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: #F4F7FB !important;
    }

    [data-testid="stSidebar"] {
        background: #14243A !important;
        color: #F1F5F9 !important;
    }

    /* Explicit foregrounds for ordinary content, independent of Streamlit's theme.
       Leave native alerts, dropdown menus and tooltips with their own palettes. */
    /* Direct element targeting (including nested Markdown labels). */
    :is([data-testid="stMain"], section.main)
    :is([data-testid="stMarkdownContainer"], [data-testid="stMarkdown"])
    :is(p, li, strong, em, h1, h2, h3, h4, h5, h6):not([data-testid="stAlert"] *):not(.bg-hero *) {
        color: #14243A !important;
    }

    :is([data-testid="stMain"], section.main)
    :is([data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *):not([data-testid="stAlert"] *) {
        color: #475569 !important;
        opacity: 1 !important;
    }

    :is([data-testid="stMain"], section.main)
    :is([data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *) {
        color: #334155 !important;
        opacity: 1 !important;
    }

    [data-testid="stSidebar"] :is(
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] *,
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] *,
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] *,
        [role="radiogroup"] label,
        [role="radiogroup"] label *
    ) {
        color: #F1F5F9 !important;
        opacity: 1 !important;
    }

    /* Sidebar selects keep a matching background and foreground. */
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: #223752 !important;
        border-color: #50647D !important;
        color: #F1F5F9 !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div * {
        color: #F1F5F9 !important;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    .section-heading {
        color: #14243A !important;
        font-size: 21px;
        font-weight: 750;
        margin-top: 15px;
        margin-bottom: 15px;
    }

    [data-testid="stMetric"] {
        background: #FFFFFF !important;
        color: #14243A !important;
        border: 1px solid #DCE4EE;
        padding: 17px;
        border-radius: 13px;
        box-shadow: 0 2px 8px rgba(20,36,58,0.04);
        min-width: 0;
    }

    /* The actual label may be a label, div, p or span depending on
       Streamlit's version. Style all of them, rather than only the wrapper. */
    [data-testid="stMetric"] :is([data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *, label, label *) {
        color: #334155 !important;
        -webkit-text-fill-color: #334155 !important;
        opacity: 1 !important;
        font-size: 0.95rem !important;
        font-weight: 650 !important;
        line-height: 1.4 !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere;
    }

    [data-testid="stMetricLabel"] svg {
        color: #334155 !important;
    }

    [data-testid="stMetric"] :is([data-testid="stMetricValue"], [data-testid="stMetricValue"] *) {
        color: #14243A !important;
        -webkit-text-fill-color: #14243A !important;
        opacity: 1 !important;
        font-weight: 750 !important;
        white-space: normal !important;
        overflow-wrap: anywhere;
        text-overflow: clip !important;
    }

    .alert-card {
        background: white;
        border-left: 5px solid #D97706;
        padding: 15px 18px;
        border-radius: 10px;
        margin-bottom: 10px;
        box-shadow: 0 2px 8px rgba(20,36,58,0.05);
    }
    .alert-card.danger { border-left-color: #DC2626; }
    .alert-card.success { border-left-color: #0D9488; }
    .alert-title {
        color: #14243A;
        font-weight: 750;
        font-size: 15px;
        margin-bottom: 4px;
    }
    .alert-description {
        color: #475569;
        font-size: 13px;
    }

    /* Responsive banner in the normal page flow, not a fixed-height iframe. */
    .bg-hero {
        box-sizing: border-box;
        width: 100%;
        padding: 27px 32px;
        border-radius: 17px;
        background: linear-gradient(115deg, #14243A 0%, #1E3A5F 65%, #2563EB 100%);
        color: #FFFFFF !important;
        box-shadow: 0 8px 24px rgba(20,36,58,0.14);
        margin-bottom: 12px;
    }
    .bg-hero .bg-kicker {
        color: #C9DFFF !important;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        margin-bottom: 12px;
    }
    .bg-hero h1 {
        color: #FFFFFF !important;
        font-size: clamp(1.65rem, 4vw, 2.125rem);
        font-weight: 800;
        margin: 0 0 10px 0;
        padding: 0;
        line-height: 1.2;
        overflow-wrap: anywhere;
    }
    .bg-hero .bg-description {
        color: #E2ECFA !important;
        font-size: 14px;
        line-height: 1.6;
        margin: 0 0 18px 0;
    }
    .bg-hero .bg-pills { display: flex; flex-wrap: wrap; gap: 7px; }
    .bg-hero .bg-pill {
        padding: 7px 12px;
        border: 1px solid rgba(255,255,255,0.38);
        border-radius: 20px;
        color: #FFFFFF !important;
        font-size: 10px;
        font-weight: 700;
        background: rgba(255,255,255,0.10);
        max-width: 100%;
        overflow-wrap: anywhere;
    }
    @media (max-width: 600px) {
        .block-container { padding-left: 1rem; padding-right: 1rem; }
        .bg-hero { padding: 23px 20px; }
        [data-testid="stMetric"] { padding: 16px; }
    }

    footer { visibility: hidden; }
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

# Keep this markup unindented in the resulting string so Markdown never
# interprets the HTML as a code block. All content here is static.
hero_html = (
    '<div class="bg-hero">'
    '<div class="bg-kicker">INTELLIGENT STRUCTURAL HEALTH MONITORING</div>'
    '<h1>BridgeGuard Command Center</h1>'
    '<p class="bg-description">A unified view of vibration, motion, '
    'environmental conditions and structural inspection.</p>'
    '<div class="bg-pills">'
    '<span class="bg-pill">ESP32-S3 SYSTEM</span>'
    '<span class="bg-pill">FASTAPI + POSTGRESQL</span>'
    '<span class="bg-pill">STRUCTURAL MONITORING</span>'
    '</div></div>'
)
st.markdown(hero_html, unsafe_allow_html=True)


# =========================================================
# 5. API FUNCTIONS
# =========================================================

def api_get(endpoint, params=None):
    try:
        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            params=params,
            timeout=60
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
        "sensor_id", "reading_time", "temperature",
        "humidity", "vibration"
    ]
    if not records:
        return pd.DataFrame(columns=columns)

    df = pd.DataFrame(records)
    if "reading_time" not in df.columns:
        for candidate in ("recorded_at", "created_at", "timestamp", "date"):
            if candidate in df.columns:
                df["reading_time"] = df[candidate]
                break

    # Limit display and export to the supported legacy channels.
    df = df.reindex(columns=columns).copy()
    df["reading_time"] = pd.to_datetime(
        df["reading_time"], errors="coerce", utc=True
    )
    for column in ("temperature", "humidity", "vibration"):
        df[column] = pd.to_numeric(df[column], errors="coerce")
        df[column] = df[column].replace(
            [float("inf"), float("-inf")], float("nan")
        )
    return df.sort_values(
        "reading_time", ascending=True, na_position="first"
    ).reset_index(drop=True)


def latest_value(df, column):
    if df.empty or column not in df.columns:
        return None

    values = df.loc[df["reading_time"].notna(), column].dropna()

    if values.empty:
        return None

    return values.iloc[-1]


def format_metric(value, suffix="", decimals=2):
    value = finite_number(value)
    if value is None:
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
            <div class="alert-title">{escape(str(title))}</div>
            <div class="alert-description">{escape(str(description))}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# ML DATA — READ ONLY, NEVER STORE OR SIMULATE ON REFRESH
# =========================================================

RISK_CLASSES = ["Healthy", "Minor", "Moderate", "Severe"]
RISK_COLORS = {
    "Healthy": "#16A34A",
    "Minor": "#D97706",
    "Moderate": "#EA580C",
    "Severe": "#DC2626"
}
SOURCE_LABELS = {
    "manual_test": "Manual test",
    "simulated": "Simulated",
    "real_sensor": "Real sensor"
}
SENSOR_GROUPS = {
    "MPU6050": {
        "accel_x_g": ("Acceleration X", "g"),
        "accel_y_g": ("Acceleration Y", "g"),
        "accel_z_g": ("Acceleration Z", "g"),
        "gyro_x_dps": ("Gyroscope X", "°/s"),
        "gyro_y_dps": ("Gyroscope Y", "°/s"),
        "gyro_z_dps": ("Gyroscope Z", "°/s")
    },
    "DHT22": {
        "temperature": ("Temperature", "°C"),
        "humidity": ("Humidity", "%")
    },
    "Piezoelectric AO/DO": {
        "rms_voltage_v": ("RMS voltage", "V"),
        "peak_voltage_v": ("Peak voltage", "V"),
        "dominant_frequency_hz": ("Dominant frequency", "Hz"),
        "impact_count": ("Impact count / window", "events")
    }
}
FEATURE_NAMES = [
    field for group in SENSOR_GROUPS.values() for field in group
]


def finite_number(value, low=None, high=None):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if not math.isfinite(number):
        return None
    if low is not None and number < low:
        return None
    if high is not None and number > high:
        return None
    return number


def format_time(value):
    time = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(time):
        return "Unknown time"
    return time.tz_convert("Asia/Kolkata").strftime("%d %b %Y, %H:%M:%S IST")


def id_value(value):
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def matching_prediction(record, bridge_id, source):
    return (
        isinstance(record, dict)
        and id_value(record.get("bridge_id")) == bridge_id
        and record.get("data_source") == source
        and record.get("risk_level") in RISK_CLASSES
    )


@st.cache_data(ttl=5, show_spinner=False)
def load_prediction_data(bridge_id, source, include_history=False):
    params = {"bridge_id": bridge_id, "data_source": source}
    latest_payload, latest_error = api_get("/ml/latest", params=params)
    latest = None

    if latest_error is None:
        if not isinstance(latest_payload, dict) or latest_payload.get("status") != "success" or "data" not in latest_payload:
            latest_error = "Unexpected response from the latest prediction API."
        else:
            candidate = latest_payload["data"]
            if candidate is not None:
                if matching_prediction(candidate, bridge_id, source):
                    latest = candidate
                else:
                    latest_error = "Prediction did not match the selected bridge or source."

    records, history_error = [], None
    if include_history:
        payload, history_error = api_get(
            "/ml/history",
            params={**params, "limit": 150}
        )
        if history_error is None:
            if (
                not isinstance(payload, dict)
                or payload.get("status") != "success"
                or not isinstance(payload.get("data"), list)
            ):
                history_error = "Unexpected response from the prediction history API."
            else:
                records = [
                    row for row in payload["data"]
                    if matching_prediction(row, bridge_id, source)
                ]
    return latest, records, latest_error, history_error


@st.cache_data(ttl=60, show_spinner=False)
def load_model_info():
    data, error = api_get("/ml/info")
    if error:
        return {}, error
    if not isinstance(data, dict):
        return {}, "Unexpected model information response."
    return data, None


def get_sensor_inputs(prediction):
    values = prediction.get("sensor_inputs") if prediction else None
    return values if isinstance(values, dict) else {}


def display_probability(value):
    return format_metric(finite_number(value, 0, 100), " %")


def show_source_notice(source):
    if source == "manual_test":
        st.warning("Manual test data selected — these are stored demonstration inputs, not live bridge measurements.")
    elif source == "simulated":
        st.warning("Simulated data selected — these are not actual sensor measurements.")
    else:
        st.info("Real sensor source selected. Only records labeled real_sensor are displayed; live device connectivity is not verified here.")
    st.caption("Experimental model trained on synthetic data. Predicted classes, scores and uncalibrated model probabilities are not a structural safety assessment.")


def render_prediction_summary(prediction, source, error=None):
    show_source_notice(source)
    if error:
        st.error("Latest prediction unavailable: " + error)
    elif prediction is None:
        st.info("No stored predictions for this bridge and data source.")

    risk_level = prediction.get("risk_level", "NO DATA") if prediction else "NO DATA"
    score = finite_number(prediction.get("risk_score"), 0, 100) if prediction else None
    probability = prediction.get("model_probability_percent") if prediction else None
    values = get_sensor_inputs(prediction)
    complete = sum(
        all(finite_number(values.get(field)) is not None for field in fields)
        for fields in SENSOR_GROUPS.values()
    )
    cols = st.columns(4)
    cols[0].metric("Predicted condition", risk_level)
    cols[1].metric("Prototype risk score", format_metric(score, " / 100"))
    cols[2].metric("Model probability", display_probability(probability))
    cols[3].metric(
        "Complete sensor input groups", f"{complete}/3",
        help="Counts all required features in each group of the selected stored prediction; this is not hardware connectivity."
    )
    if prediction:
        st.caption(
            f"Prediction #{prediction.get('prediction_id', 'Unknown')} | "
            f"Bridge #{prediction.get('bridge_id', 'Unknown')} | "
            f"Model v{prediction.get('model_version', 'Unknown')} | "
            f"{format_time(prediction.get('prediction_time'))}"
        )
    else:
        st.caption("OV5640 camera is separate and excluded from the three sensor input groups.")


def render_prediction_details(prediction):
    if not prediction:
        return

    score = finite_number(prediction.get("risk_score"), 0, 100)
    chart1, chart2 = st.columns(2)

    with chart1:
        st.markdown("**Prototype Risk Score**")
        if score is None:
            st.info("Risk score is not available.")
        else:
            # No invented risk thresholds or engineering safety zones.
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=score,
                number={"suffix": " / 100", "valueformat": ".2f"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": BLUE},
                    "bgcolor": "#E6EBF2",
                    "borderwidth": 0
                }
            ))
            fig.update_layout(
                template="plotly_white",
                height=300, margin=dict(l=25, r=25, t=25, b=10),
                paper_bgcolor="white", font=dict(color=NAVY)
            )
            st.plotly_chart(fig, use_container_width=True, theme=None)
        st.caption("Ordinal model score — not a probability of bridge failure.")

    with chart2:
        st.markdown("**Model Class Probabilities**")
        probabilities = prediction.get("class_probabilities")
        probabilities = probabilities if isinstance(probabilities, dict) else {}
        data = pd.DataFrame([
            {"Condition": label, "Probability (%)": finite_number(probabilities.get(label), 0, 100)}
            for label in RISK_CLASSES
        ]).dropna(subset=["Probability (%)"])
        if data.empty:
            st.info("Class probabilities are not available.")
        else:
            fig = px.bar(
                data, x="Condition", y="Probability (%)",
                color="Condition", color_discrete_map=RISK_COLORS,
                category_orders={"Condition": RISK_CLASSES},
                range_y=[0, 100]
            )
            fig.update_traces(texttemplate="%{y:.2f}%", textposition="auto")
            fig.update_layout(
                template="plotly_white",
                height=300, showlegend=False, margin=dict(l=15, r=15, t=15, b=15),
                plot_bgcolor="white", paper_bgcolor="white", font=dict(color=NAVY)
            )
            st.plotly_chart(fig, use_container_width=True, theme=None)

    section("Sensor Hardware and Prediction Inputs")
    st.caption("These are the twelve values used for the selected prediction, not a live device connectivity check.")
    inputs = get_sensor_inputs(prediction)
    columns = st.columns(3)
    for col, (group, fields) in zip(columns, SENSOR_GROUPS.items()):
        with col:
            st.markdown(f"**{group}**")
            valid = sum(finite_number(inputs.get(field)) is not None for field in fields)
            st.caption(f"{valid}/{len(fields)} features available")
            for field, (label, unit) in fields.items():
                value = finite_number(inputs.get(field))
                st.metric(
                    label,
                    format_metric(value, " " + unit, 0 if field == "impact_count" else 3)
                )

    st.caption(
        "Impact measurement window: "
        + str(prediction.get("impact_window_seconds", "Unknown"))
        + " seconds. Camera inspections are independent."
    )
    warnings = prediction.get("input_warnings")
    if isinstance(warnings, list) and warnings:
        for warning in warnings:
            st.warning(str(warning))
    elif isinstance(warnings, list):
        st.caption("No input warnings were reported by the model. This is not sensor calibration or safety validation.")


def prediction_dataframe(records):
    rows = []
    for prediction in records:
        row = {
            "prediction_id": id_value(prediction.get("prediction_id")),
            "bridge_id": id_value(prediction.get("bridge_id")),
            "prediction_time": prediction.get("prediction_time"),
            "risk_level": prediction.get("risk_level"),
            "risk_score": finite_number(prediction.get("risk_score"), 0, 100),
            "model_probability_percent": finite_number(prediction.get("model_probability_percent"), 0, 100),
            "data_source": prediction.get("data_source"),
            "model_version": prediction.get("model_version"),
            "dataset_type": prediction.get("dataset_type"),
            "prototype_only": prediction.get("prototype_only"),
            "real_world_validated": prediction.get("real_world_validated")
        }
        inputs = get_sensor_inputs(prediction)
        for field in FEATURE_NAMES:
            row[field] = finite_number(inputs.get(field))
        probs = prediction.get("class_probabilities")
        probs = probs if isinstance(probs, dict) else {}
        for label in RISK_CLASSES:
            row[f"probability_{label.lower()}_percent"] = finite_number(probs.get(label), 0, 100)
        rows.append(row)

    df = pd.DataFrame(rows)
    if not df.empty:
        df["prediction_time"] = pd.to_datetime(
            df["prediction_time"], errors="coerce", utc=True
        )
        df = df.sort_values(
            ["prediction_time", "prediction_id"],
            ascending=[True, True], na_position="first"
        ).reset_index(drop=True)
    return df


def render_prediction_history(records, source, bridge_id, error=None, show_chart=True):
    section("Stored Prediction History")
    if error:
        st.error("Prediction history unavailable: " + error)
        return

    df = prediction_dataframe(records)
    if df.empty:
        st.info("No history for the selected bridge and data source.")
        return

    st.caption(f"{len(df)} retrieved records | {SOURCE_LABELS[source]} | Bridge #{bridge_id}. Up to 150 most recent records.")
    chart_data = df.dropna(subset=["prediction_time", "risk_score"]).copy()
    if show_chart and not chart_data.empty:
        chart_data["Time (IST)"] = chart_data["prediction_time"].dt.tz_convert("Asia/Kolkata")
        fig = px.line(
            chart_data, x="Time (IST)", y="risk_score", markers=True,
            hover_data=["risk_level", "prediction_id", "model_version"],
            labels={"risk_score": "Prototype risk score / 100"},
            range_y=[0, 100]
        )
        fig.update_traces(line_color=BLUE)
        fig.update_layout(
            template="plotly_white",
            height=335, plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=15, r=15, t=15, b=15), font=dict(color=NAVY)
        )
        st.plotly_chart(fig, use_container_width=True, theme=None)
        if len(chart_data) == 1:
            st.caption("One recorded prediction is available; a trend requires additional records.")

    display = df[[
        "prediction_id", "prediction_time", "risk_level",
        "risk_score", "model_probability_percent",
        "model_version", "data_source"
    ]].copy()
    display["prediction_time"] = display["prediction_time"].map(format_time)
    st.dataframe(display.iloc[::-1], use_container_width=True, hide_index=True)
    st.download_button(
        "Download ML Prediction History CSV",
        data=df.iloc[::-1].to_csv(index=False).encode("utf-8"),
        file_name=f"bridgeguard_predictions_bridge_{bridge_id}_{source}.csv",
        mime="text/csv"
    )
    st.caption("CSV includes the stored input features and class probabilities; timestamps in the CSV are UTC.")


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

bridges = [row for row in bridges if isinstance(row, dict)]
sensors = [row for row in sensors if isinstance(row, dict)]
raw_readings = [row for row in raw_readings if isinstance(row, dict)]

# Exclude obsolete hardware registrations from this dashboard.
sensors = [
    row for row in sensors
    if not any(
        obsolete in (str(row.get("sensor_type") or "") + " " + str(row.get("sensor_name") or "")).lower()
        for obsolete in ("strain", "displacement", "sm111", "sm-111")
    )
]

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

    bridge_options = {
        id_value(row.get("bridge_id")): str(row.get("bridge_name") or "Unnamed bridge")
        for row in bridges if id_value(row.get("bridge_id")) is not None
    }
    if bridge_options:
        bridge_id = st.selectbox(
            "Bridge",
            options=sorted(bridge_options),
            format_func=lambda value: f"{bridge_options[value]} (#{value})"
        )
    else:
        bridge_id = 1
        st.caption("Bridge list unavailable; using configured test bridge #1.")

    data_source = st.selectbox(
        "ML prediction data source",
        options=list(SOURCE_LABELS),
        format_func=lambda source: SOURCE_LABELS[source],
        help="Select one source. Test predictions are never presented as live sensor readings."
    )
    st.caption("Auto refresh: every 10 seconds")
    st.caption("BridgeGuard Development Build")


# Scope raw sensor history to the selected bridge's supported sensors.
selected_sensors = [
    row for row in sensors if id_value(row.get("bridge_id")) == bridge_id
]
sensor_ids = {
    id_value(row.get("sensor_id")) for row in selected_sensors
    if id_value(row.get("sensor_id")) is not None
}
history = prepare_readings([
    row for row in raw_readings if id_value(row.get("sensor_id")) in sensor_ids
])
temperature = latest_value(history, "temperature")
humidity = latest_value(history, "humidity")
vibration = latest_value(history, "vibration")

# Request ML history only on the pages that use it.
latest_prediction, ml_records, latest_error, ml_history_error = (
    load_prediction_data(bridge_id, data_source, page in ("Risk Prediction", "Reports & Alerts"))
    if page in ("Command Center", "Risk Prediction", "Reports & Alerts")
    else (None, [], None, None)
)


# =========================================================
# 9. COMMAND CENTER
# =========================================================

if page == "Command Center":

    section("AI Risk Prediction")
    render_prediction_summary(latest_prediction, data_source, latest_error)

    section("Stored Sensor Readings")
    st.caption("Legacy sensor-data records do not identify data source. Recency is not proof of live ESP32 connectivity.")

    c1, c2, c3 = st.columns(3)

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

    section("System Overview")

    s1, s2, s3 = st.columns(3)

    with s1:
        st.metric("Registered Bridges", len(bridges))

    with s2:
        st.metric("Registered Sensors", len(selected_sensors))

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
            "No matching legacy sensor records were returned. "
            "No substitute readings are fabricated.",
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
                    "Recent Stored Reading",
                    "The API returned a recent stored reading; its source is not identified.",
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
                template="plotly_white",
                height=310,
                plot_bgcolor="white",
                paper_bgcolor="white",
                font=dict(color=NAVY)
            )

            st.plotly_chart(
                fig,
                theme=None,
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
                template="plotly_white",
                height=310,
                plot_bgcolor="white",
                paper_bgcolor="white",
                font=dict(color=NAVY)
            )

            st.plotly_chart(
                fig,
                theme=None,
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
        "Stored legacy sensor readings for the selected bridge. Source is not identified by this endpoint."
    )

    channel = st.selectbox(
        "Select Sensor Channel",
        [
            "temperature",
            "humidity",
            "vibration"
        ]
    )

    labels = {
        "temperature": "Temperature (°C)",
        "humidity": "Humidity (%)",
        "vibration": "Vibration (API units)"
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
            template="plotly_white",
            height=430,
            plot_bgcolor="white",
            paper_bgcolor="white",
            font=dict(color=NAVY)
        )

        st.plotly_chart(
            fig,
            theme=None,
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

    if selected_sensors:
        st.dataframe(
            pd.DataFrame(selected_sensors),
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
    st.caption("Stored legacy sensor readings for the selected bridge; source is not identified.")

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
    render_prediction_summary(latest_prediction, data_source, latest_error)
    render_prediction_details(latest_prediction)

    # Display verified model metadata separately from a stored prediction.
    section("Model Information")
    info, info_error = load_model_info()
    if info_error:
        st.info("Model information unavailable: " + info_error)
    else:
        evaluation = info.get("evaluation")
        evaluation = evaluation if isinstance(evaluation, dict) else {}
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Model version", str(info.get("model_version", "Unknown")))
        m2.metric("Decision trees", str(info.get("number_of_trees", "Unknown")))
        m3.metric("Synthetic test accuracy", display_probability(evaluation.get("accuracy_percent")))
        m4.metric("Synthetic Severe recall", display_probability(evaluation.get("severe_recall_percent")))
        st.caption("Evaluation metrics describe the independent synthetic test set, not real-world structural safety performance.")

    render_prediction_history(ml_records, data_source, bridge_id, ml_history_error)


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

    report_errors = api_errors + [error for error in (latest_error, ml_history_error) if error]

    if report_errors:

        for error in report_errors:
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


    show_source_notice(data_source)
    render_prediction_history(
        ml_records, data_source, bridge_id, ml_history_error, show_chart=False
    )


# =========================================================
# 15. FOOTER
# =========================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#475569;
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
