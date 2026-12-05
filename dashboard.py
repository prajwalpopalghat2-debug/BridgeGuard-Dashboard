import streamlit as st
import requests
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="BridgeGuard | Structural Intelligence", page_icon="🌉", layout="wide")

NAVY, BLUE, TEAL, AMBER, RED = "#14243A", "#2563EB", "#0D9488", "#D97706", "#DC2626"
MUTED, BG = "#64748B", "#F3F6FA"
st_autorefresh(interval=10_000, key="bridgeguard_preview_refresh")

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{{font-family:'DM Sans',sans-serif}}
.stApp{{background:{BG}}}
[data-testid="stSidebar"]{{background:{NAVY}}}
[data-testid="stSidebar"] *{{color:#E8EEF7!important}}
.block-container{{padding-top:1.5rem;max-width:1500px}}
.hero{{background:linear-gradient(110deg,rgba(20,36,58,.98),rgba(37,99,235,.82)),url('https://images.unsplash.com/photo-1519501025264-65ba15a82390?w=1800') center/cover;border-radius:20px;padding:30px 34px;color:white;margin-bottom:18px;box-shadow:0 12px 30px rgba(20,36,58,.16)}}
.kicker{{color:#BBD1EA;font-size:11px;letter-spacing:2px;font-weight:800}}
.hero h1{{font-size:32px;font-weight:800;margin:7px 0 4px;color:white}}
.hero p{{color:#E2EAF5;font-size:14px}}
.pill{{display:inline-block;padding:6px 11px;border-radius:30px;background:rgba(255,255,255,.14);font-size:11px;font-weight:700}}
.section{{color:{NAVY};font-size:19px;font-weight:800;margin:12px 0}}
.metric{{background:white;border:1px solid #E5EAF1;border-radius:16px;padding:17px 18px;box-shadow:0 4px 16px rgba(20,36,58,.045);min-height:118px}}
.label{{color:{MUTED};font-size:12px;font-weight:700}}
.value{{color:{NAVY};font-size:27px;font-weight:800;margin-top:7px}}
.foot{{color:{MUTED};font-size:11px;margin-top:3px}}
div[data-testid="stMetric"]{{background:white;border:1px solid #E5EAF1;padding:14px 16px;border-radius:14px}}
</style>
""", unsafe_allow_html=True)


# ============================================================
# BRIDGEGUARD LIVE API INTEGRATION
# ============================================================

API_BASE_URL = "https://bridgeguard-api-nw07.onrender.com"

@st.cache_data(ttl=5)
def fetch_bridgeguard_data():
    """Fetch bridge, sensor and reading data from FastAPI."""

    bridges_response = requests.get(
        f"{API_BASE_URL}/api/v1/bridges",
        timeout=20
    )
    bridges_response.raise_for_status()

    sensors_response = requests.get(
        f"{API_BASE_URL}/api/v1/sensors",
        timeout=20
    )
    sensors_response.raise_for_status()

    readings_response = requests.get(
        f"{API_BASE_URL}/api/v1/sensor-data",
        params={"limit": 150},
        timeout=20
    )
    readings_response.raise_for_status()

    return (
        bridges_response.json(),
        sensors_response.json(),
        readings_response.json()
    )

try:
    bridges, sensors, api_readings = fetch_bridgeguard_data()
    api_connected = True
    api_error = None

except requests.RequestException as error:
    bridges, sensors, api_readings = [], [], []
    api_connected = False
    api_error = str(error)

# Convert API readings into dashboard format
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

    # MPU6050 acceleration is not yet provided by the API.
    history["Acceleration X (g)"] = np.nan
    history["Acceleration Y (g)"] = np.nan
    history["Acceleration Z (g)"] = np.nan

    history = history.sort_values("Timestamp").reset_index(drop=True)

else:
    history = pd.DataFrame(columns=[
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

# Current reading and preliminary indicator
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

rng=np.random.default_rng()
new=pd.DataFrame([{
    "Timestamp":datetime.now(),
    "Temperature (°C)":float(np.clip(rng.normal(30.2,1.2),25,38)),
    "Humidity (%)":float(np.clip(rng.normal(64,5),40,85)),
    "Vibration (units)":float(np.clip(rng.normal(2,.42),.4,5)),
    "Acceleration X (g)":float(rng.normal(.015,.035)),
    "Acceleration Y (g)":float(rng.normal(.008,.035)),
    "Acceleration Z (g)":float(rng.normal(1,.03)),
}])
history=pd.concat([st.session_state.history,new],ignore_index=True).tail(150)
st.session_state.history=history
latest,prev=history.iloc[-1],history.iloc[-2]
vib=float(latest["Vibration (units)"])
state="HIGH" if vib>=3.8 else "MODERATE" if vib>=2.8 else "NORMAL"
state_color=RED if state=="HIGH" else AMBER if state=="MODERATE" else TEAL

with st.sidebar:
    st.markdown("## 🌉 BridgeGuard")
    st.caption("STRUCTURAL INTELLIGENCE PLATFORM")
    st.divider()
    page=st.radio("WORKSPACE",["Command Center","Sensor Intelligence","Environment","Crack Detection","Reports & Alerts"])
    st.divider()
    st.markdown("**MONITORING ASSETS**")
    st.write("🌉 Bridge Test-01")
    st.write("📡 ESP32-S3 Gateway")
st.write("🟢 FastAPI connection" if api_connected else "🔴 API disconnected")
st.write(f"🌉 Bridges: {len(bridges)}")
st.write(f"📡 Sensors: {len(sensors)}")
st.caption("BUILD 2.0 · LIVE API INTEGRATION")
st.markdown("""
<div class="hero">
 <div class="kicker">INTELLIGENT STRUCTURAL HEALTH MONITORING</div>
 <h1>BridgeGuard Command Center</h1>
 <p>A unified view of vibration, motion, environmental conditions and structural inspection.</p>
 <span class="pill">● SYSTEM PREVIEW</span> &nbsp; <span class="pill">ESP32-S3 ARCHITECTURE</span> &nbsp; <span class="pill">AUTO REFRESH · 10 SEC</span>
</div>
""",unsafe_allow_html=True)
if api_connected:
    st.success(
        f"LIVE API CONNECTED · {len(bridges)} bridge(s) · "
        f"{len(sensors)} sensor(s) · "
        f"{len(api_readings)} stored reading(s)"
    )
else:
    st.error(f"FastAPI connection failed: {api_error}")

if history.empty:
    st.warning("API is reachable, but no sensor readings are available yet.")
    st.stop()
def style_chart(fig,height=340):
    fig.update_layout(height=height,paper_bgcolor="white",plot_bgcolor="white",
        font=dict(family="DM Sans",color=NAVY,size=11),margin=dict(l=12,r=12,t=48,b=12),
        legend=dict(orientation="h",y=1.12,x=0),hovermode="x unified")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#EEF2F6",zeroline=False)
    return fig

if page=="Command Center":
    st.markdown('<div class="section">Live system snapshot</div>',unsafe_allow_html=True)
  metrics = [
    (
        "AIR TEMPERATURE",
        f"{temperature:.1f} °C" if pd.notna(temperature) else "N/A",
        "DHT22 · API reading"
    ),
    (
        "RELATIVE HUMIDITY",
        f"{humidity:.1f} %" if pd.notna(humidity) else "N/A",
        "DHT22 · API reading"
    ),
    (
        "VIBRATION LEVEL",
        f"{vib:.3f}" if vib is not None else "N/A",
        f"Piezo · {state}"
    ),
    (
        "STRUCTURAL STATUS",
        state,
        "Preliminary indicator only"
    )
]
    cols=st.columns(4)
    for col,(label,value,foot) in zip(cols,metrics):
        col.markdown(f'<div class="metric"><div class="label">{label}</div><div class="value">{value}</div><div class="foot">{foot}</div></div>',unsafe_allow_html=True)
    st.markdown('<div class="section">Structural behaviour</div>',unsafe_allow_html=True)
    a,b=st.columns([1.4,1])
    with a:
        fig=px.line(history,x="Timestamp",y="Vibration (units)",title="Piezo vibration trend",markers=True)
        fig.update_traces(line=dict(color=TEAL,width=3),marker=dict(size=5))
        st.plotly_chart(style_chart(fig),use_container_width=True)
    with b:
        fig=go.Figure()
        for col,color,name in [("Acceleration X (g)",BLUE,"X axis"),("Acceleration Y (g)",TEAL,"Y axis"),("Acceleration Z (g)",AMBER,"Z axis")]:
            fig.add_trace(go.Scatter(x=history.Timestamp,y=history[col],name=name,mode="lines",line=dict(color=color,width=2)))
        fig.update_layout(title="MPU6050 · 3-axis acceleration")
        st.plotly_chart(style_chart(fig),use_container_width=True)
    a,b=st.columns([1.2,1])
    with a:
        st.markdown('<div class="section">Environmental profile</div>',unsafe_allow_html=True)
        env=history[["Timestamp","Temperature (°C)","Humidity (%)"]].melt(id_vars="Timestamp",var_name="Metric",value_name="Reading")
        st.plotly_chart(style_chart(px.line(env,x="Timestamp",y="Reading",color="Metric")),use_container_width=True)
  with b:
    st.markdown(
        '<div class="section">MPU6050 · 3-axis acceleration</div>',
        unsafe_allow_html=True
    )

    st.info(
        "MPU6050 acceleration is not yet available from the "
        "FastAPI sensor-data endpoint. We will add it during "
        "the ESP32-S3 integration."
    )
        st.write("🟢 MPU6050 · Motion")
        st.write("🟢 SM111 · Vibration")
        st.write("🟢 DHT22 · Environment")
        st.write("🟡 OV5640 · Camera integration pending")

elif page=="Sensor Intelligence":
    st.markdown('<div class="section">Sensor intelligence & trends</div>',unsafe_allow_html=True)
    selected=st.selectbox("Select parameter",["Vibration (units)","Acceleration X (g)","Acceleration Y (g)","Acceleration Z (g)","Temperature (°C)","Humidity (%)"])
    fig=px.area(history,x="Timestamp",y=selected,title=f"{selected} · recent history")
    fig.update_traces(line_color=BLUE,fillcolor="rgba(37,99,235,.12)")
    st.plotly_chart(style_chart(fig,420),use_container_width=True)
    st.dataframe(history.tail(20).sort_values("Timestamp",ascending=False),use_container_width=True,hide_index=True)

elif page=="Environment":
    st.markdown('<div class="section">Environmental monitoring</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    a.metric("Temperature",f"{latest['Temperature (°C)']:.1f} °C")
    b.metric("Humidity",f"{latest['Humidity (%)']:.1f} %")
    fig=px.line(history,x="Timestamp",y=["Temperature (°C)","Humidity (%)"],title="Temperature and humidity history")
    st.plotly_chart(style_chart(fig,400),use_container_width=True)
    st.warning("Any risk thresholds in this preview are illustrative only, not validated bridge-safety limits.")

elif page=="Crack Detection":
    st.markdown('<div class="section">Visual inspection workspace</div>',unsafe_allow_html=True)
    st.warning("OV5640 camera and AI crack-classification pipeline are not connected yet.")
    st.image("https://images.unsplash.com/photo-1519501025264-65ba15a82390?w=1400",caption="Illustrative infrastructure image — not a live camera feed or crack analysis.",use_container_width=True)
    uploaded=st.file_uploader("Preview an inspection image (optional)",type=["jpg","jpeg","png"])
    if uploaded:
        st.image(uploaded,caption="Uploaded image — AI analysis is not enabled yet.",use_container_width=True)
    x,y,z=st.columns(3)
    x.metric("Camera status","Pending")
    y.metric("Crack detection","Not connected")
    z.metric("Severity classification","Pending")

elif page=="Reports & Alerts":
    st.markdown('<div class="section">Alerts & data export</div>',unsafe_allow_html=True)
    if state=="HIGH": st.error("High vibration indicator in simulated preview data.")
    elif state=="MODERATE": st.warning("Moderate vibration indicator in simulated preview data.")
    else: st.success("No high-vibration indicator in the latest simulated preview reading.")
    st.caption("Alert bands are illustrative UI thresholds, not validated structural safety criteria.")
    st.download_button("⬇ Download preview readings (CSV)",history.to_csv(index=False).encode("utf-8"),"bridgeguard_preview_readings.csv","text/csv")
    st.dataframe(history.tail(25).sort_values("Timestamp",ascending=False),use_container_width=True,hide_index=True)

st.divider()
st.markdown(f"<div style='text-align:center;color:{MUTED};font-size:11px'>BRIDGEGUARD · STRUCTURAL INTELLIGENCE PLATFORM · PREVIEW BUILD<br>Last refresh: {datetime.now().strftime('%d %b %Y · %I:%M:%S %p')} · Demo values only · Strain gauge excluded</div>",unsafe_allow_html=True)
