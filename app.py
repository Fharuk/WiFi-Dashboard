import streamlit as st
import speedtest
import sqlite3
import pandas as pd
import time

# --- CONFIGURATION ---
DB_NAME = "network_stats.db"

# --- BACKEND FUNCTIONS (The Engine) ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS speed_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            download_mbps REAL,
            upload_mbps REAL,
            ping_ms REAL,
            server_host TEXT
        )
    ''')
    conn.commit()
    conn.close()

def run_test():
    """Runs the speedtest and returns a dict."""
    st_tester = speedtest.Speedtest()
    st_tester.get_best_server()
    download = st_tester.download() / 1_000_000  # Convert to Mbps
    upload = st_tester.upload() / 1_000_000      # Convert to Mbps
    ping = st_tester.results.ping
    server = st_tester.results.server['host']
    
    return {
        "download": round(download, 2),
        "upload": round(upload, 2),
        "ping": round(ping, 2),
        "server": server
    }

def save_result(data):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        INSERT INTO speed_tests (download_mbps, upload_mbps, ping_ms, server_host)
        VALUES (?, ?, ?, ?)
    ''', (data['download'], data['upload'], data['ping'], data['server']))
    conn.commit()
    conn.close()

def load_data():
    """Loads history from DB into a Pandas DataFrame."""
    conn = sqlite3.connect(DB_NAME)
    query = "SELECT * FROM speed_tests ORDER BY id DESC"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

# --- FRONTEND (The UI) ---
st.set_page_config(page_title="WiFi Auditor", page_icon="📡")

# 1. Initialize DB on app start
init_db()

# 2. Header
st.title("📡 Corporate WiFi Speed Auditor")
st.markdown("Monitor network performance, detect outages, and verify ISP SLAs.")

# 3. The "Action" Section (Sidebar)
with st.sidebar:
    st.header("Controls")
    if st.button("🚀 Run Speed Test Now", type="primary"):
        with st.spinner("Ping test in progress... (This takes ~30s)"):
            try:
                # Run the test
                results = run_test()
                # Save to DB
                save_result(results)
                st.success("Test Complete! Data logged.")
                time.sleep(1) 
                st.rerun() # Refresh the page to show new data
            except Exception as e:
                st.error(f"Test Failed: {e}")

    st.markdown("---")
    st.caption("Built with Python & Streamlit")

# 4. The "Dashboard" Section
df = load_data()

if not df.empty:
    # Get the latest test
    latest = df.iloc[0]
    
    # KPI Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Download", f"{latest['download_mbps']} Mbps", delta_color="normal")
    col2.metric("Upload", f"{latest['upload_mbps']} Mbps", delta_color="normal")
    col3.metric("Ping", f"{latest['ping_ms']} ms", delta_color="inverse") # Inverse because lower ping is better
    col4.metric("Server", latest['server_host'])

    st.markdown("### 📈 Performance Trends")
    
    # Charting
    # We need to set the timestamp as the index for the chart to work beautifully
    chart_data = df[['timestamp', 'download_mbps', 'upload_mbps']].copy()
    chart_data['timestamp'] = pd.to_datetime(chart_data['timestamp'])
    chart_data = chart_data.set_index('timestamp')
    
    st.line_chart(chart_data)

    # Raw Data Table (Hidden inside an expander to keep UI clean)
    with st.expander("View Raw Audit Logs"):
        st.dataframe(df)

else:
    st.info("No data found. Click 'Run Speed Test Now' in the sidebar to start auditing.")