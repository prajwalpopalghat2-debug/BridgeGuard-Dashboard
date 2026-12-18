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
