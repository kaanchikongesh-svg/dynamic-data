import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from blockchain import DataSource, OperationType
from datetime import datetime
import json

# API Configuration
API_URL = "http://localhost:8000"

st.set_page_config(page_title="Provenant - Data Trust Ledger", page_icon="🏛️", layout="wide")

# CSS and Styles (Keeping the same premium styles)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp { background: radial-gradient(circle at 10% 20%, rgb(18, 18, 25) 0%, rgb(10, 10, 12) 90.2%); color: #e0e0e0; }
    section[data-testid="stSidebar"] { background-color: rgba(20, 20, 25, 0.8) !important; border-right: 1px solid rgba(255, 255, 255, 0.1); }
    .stMetric { background: rgba(255, 255, 255, 0.03); padding: 20px; border-radius: 15px; border: 1px solid rgba(255, 255, 255, 0.05); }
    div[data-testid="stExpander"] { background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 10px; }
    .main-title { font-size: 2.5rem; font-weight: 700; background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 1rem; }
    .sub-title { color: #90a4ae; font-size: 1.1rem; margin-bottom: 2rem; }
    .stButton > button { background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%); color: white !important; border: none; font-weight: 600; border-radius: 8px; transition: all 0.3s ease; }
    .stButton > button:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(79, 172, 254, 0.4); }
</style>
""", unsafe_allow_html=True)

# Helper for API calls
def get_datasets():
    try:
        r = requests.get(f"{API_URL}/datasets")
        return r.json() if r.status_code == 200 else {}
    except: return {}

def get_history(did):
    try:
        r = requests.get(f"{API_URL}/history/{did}")
        return r.json() if r.status_code == 200 else []
    except: return []

def get_trust_history(did):
    try:
        r = requests.get(f"{API_URL}/trust-history/{did}")
        return r.json() if r.status_code == 200 else []
    except: return []

# Sidebar UI
with st.sidebar:
    st.markdown("<h2 style='text-align: center; color: #4facfe;'>Provenant</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 0.8rem; color: #78909c;'>Distributed Trust Layer</p>", unsafe_allow_html=True)
    st.divider()
    page = st.radio("Navigation", ["Overview Dashboard", "Data Ingestion", "Transformation Logs", "Access Audit"], label_visibility="collapsed")
    st.divider()
    try:
        health = requests.get(f"{API_URL}/health").json()
        st.success("API: Connected")
    except:
        st.error("API: Disconnected")
    st.caption("Backend Infrastructure: FastAPI")

# Logic
datasets = get_datasets()

if page == "Overview Dashboard":
    st.markdown("<h1 class='main-title'>Network Overview</h1>", unsafe_allow_html=True)
    if not datasets:
        st.warning("No data found in distributed ledger. Ingest an asset to initialize.")
    else:
        # Prepare DF
        rows = []
        for did, meta in datasets.items():
            rows.append({
                "ID": did, "Name": meta["name"], "Source": meta["source"],
                "Trust": f"{meta['trust_score']}%", "Status": meta["classification"],
                "Updates": meta["transform_count"], "Anomalies": meta["unusual_access"]
            })
        df = pd.DataFrame(rows)
        
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Assets", len(datasets))
        m2.metric("High Trust", len(df[df["Status"]=="High Trust"]))
        m3.metric("Critical", len(df[df["Status"]=="Low Trust"]), delta_color="inverse")
        m4.metric("Avg Trust", f"{df['Trust'].str.replace('%','').astype(float).mean():.1f}%")

        st.dataframe(df, use_container_width=True, hide_index=True)
        st.divider()
        
        selected_id = st.selectbox("Deep Search Asset History", options=list(datasets.keys()))
        if selected_id:
            c1, c2 = st.columns([1, 1.5])
            with c1:
                st.markdown("#### Evolution")
                thist = get_trust_history(selected_id)
                if thist:
                    th_df = pd.DataFrame(thist)
                    fig = px.area(th_df, x="timestamp", y="score", template="plotly_dark", range_y=[0,105])
                    fig.update_traces(line_color="#4facfe", fillcolor="rgba(79, 172, 254, 0.1)")
                    st.plotly_chart(fig, use_container_width=True)
            with c2:
                st.markdown("#### Block Ledger")
                blist = get_history(selected_id)
                for b in reversed(blist):
                    with st.expander(f"Block #{b['index']} | {b['operation'].capitalize()}"):
                        st.caption(f"SIGNATURE: {b['hash']}")
                        st.json(b['details'])

elif page == "Data Ingestion":
    st.markdown("<h1 class='main-title'>Ingest Gateway</h1>", unsafe_allow_html=True)
    with st.form("ingest"):
        name = st.text_input("Asset Name")
        source = st.selectbox("Source Protocol", [DataSource.GOVT, DataSource.API, DataSource.CSV, DataSource.UNKNOWN])
        dtype = st.selectbox("Format", ["JSON", "CSV", "SQL", "Parquet"])
        if st.form_submit_button("Commit to Registry"):
            r = requests.post(f"{API_URL}/ingest", json={"name":name, "source_type":source, "data_type":dtype})
            if r.status_code == 200:
                st.toast(f"Asset Created: {r.json()['data_id']}")
                st.success("Synchronized with distributed backend.")

elif page == "Transformation Logs":
    st.markdown("<h1 class='main-title'>Compute Logs</h1>", unsafe_allow_html=True)
    if not datasets: st.warning("No assets.")
    else:
        did = st.selectbox("Asset", options=list(datasets.keys()))
        ttype = st.selectbox("Op", ["Merge", "Filter", "Clean", "Redact"])
        desc = st.text_area("Notes")
        if st.button("Log Transformation"):
            r = requests.post(f"{API_URL}/transform", json={"data_id":did, "transform_type":ttype, "description":desc})
            if r.status_code == 200: st.success(f"Ledger Updated. Score: {r.json()['score']}%")

elif page == "Access Audit":
    st.markdown("<h1 class='main-title'>Access Simulation</h1>", unsafe_allow_html=True)
    if not datasets: st.warning("No assets.")
    else:
        did = st.selectbox("Asset", options=list(datasets.keys()))
        acc = st.text_input("Accessor")
        anomaly = st.toggle("Trigger Anomaly Alert")
        if st.button("Record Access"):
            r = requests.post(f"{API_URL}/access", json={"data_id":did, "accessor":acc, "is_anomalous":anomaly})
            if r.status_code == 200: 
                if anomaly: st.error("Penalty Applied to Trust Score.")
                else: st.success("Access securely logged.")
