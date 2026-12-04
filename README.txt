BRIDGEGUARD PREMIUM DASHBOARD

LOCAL RUN (Windows PowerShell):
1. Extract ZIP and open the folder in VS Code.
2. Run:
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   streamlit run dashboard.py

DEPLOY:
Upload dashboard.py and requirements.txt to your existing GitHub repository.
Keep branch main and main file path dashboard.py. Commit changes; Streamlit Cloud
should redeploy the app. Existing app URL should remain the same.

IMPORTANT:
This preview uses simulated values refreshing every 10 seconds. It is not connected
to ESP32, FastAPI or PostgreSQL. Camera image is illustrative, not a live feed.
No strain gauge is included. Alert thresholds are illustrative, not engineering limits.
