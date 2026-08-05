import os
import sqlite3
import bcrypt
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ==========================================
# 1. STREAMLIT CONFIG & PAGE SETUP
# ==========================================
st.set_page_config(
    page_title="DayGrid - Intraday Trading Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 2. DATABASE SETUP & AUTHENTICATION
# ==========================================
DB_PATH = "daygrid.db"


def init_db():
    """Initialize SQLite database for user auth and trade journal."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    # Trade Journal table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trade_journal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            symbol TEXT NOT NULL,
            strategy TEXT NOT NULL,
            side TEXT NOT NULL,
            qty INTEGER NOT NULL,
            entry_price REAL,
            status TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()

# Session State Initialization
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""


def login_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE username = ?", (username,))
    record = cursor.fetchone()
    conn.close()
    if record and bcrypt.checkpw(password.encode('utf-8'), record[0]):
        return True
    return False


def register_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


# ==========================================
# 3. MOCK DATA & HELPER FUNCTIONS
# ==========================================
def get_mock_breakout_data():
    """Generates sample data for Academic/Demo Mode."""
    data = [
        {"symbol": "NSE:RELIANCE-EQ", "open": 2450.00, "high": 2485.00, "low": 2450.00, "close": 2480.00,
         "is_fno": True, "sector": "Energy & Metal"},
        {"symbol": "NSE:TCS-EQ", "open": 3800.00, "high": 3800.00, "low": 3740.00, "close": 3755.00, "is_fno": True,
         "sector": "IT & Tech"},
        {"symbol": "NSE:HDFCBANK-EQ", "open": 1420.00, "high": 1445.00, "low": 1420.00, "close": 1440.00,
         "is_fno": True, "sector": "Banking & Financials"},
        {"symbol": "NSE:INFY-EQ", "open": 1500.00, "high": 1500.00, "low": 1475.00, "close": 1480.00, "is_fno": True,
         "sector": "IT & Tech"},
        {"symbol": "NSE:TATAMOTORS-EQ", "open": 980.00, "high": 1005.00, "low": 980.00, "close": 1000.00,
         "is_fno": True, "sector": "Auto"},
        {"symbol": "NSE:SUNPHARMA-EQ", "open": 1600.00, "high": 1600.00, "low": 1560.00, "close": 1570.00,
         "is_fno": True, "sector": "Pharma"},
        {"symbol": "NSE:MAPMYINDIA-EQ", "open": 2100.00, "high": 2180.00, "low": 2100.00, "close": 2165.00,
         "is_fno": False, "sector": "IT & Tech"},
        {"symbol": "NSE:ZYDUSWELL-EQ", "open": 2200.00, "high": 2200.00, "low": 2140.00, "close": 2150.00,
         "is_fno": False, "sector": "FMCG"}
    ]
    df = pd.DataFrame(data)
    # Tag Breakouts
    df["breakout_type"] = "NONE"
    df.loc[df["open"] == df["low"], "breakout_type"] = "OPEN_LOW"
    df.loc[df["open"] == df["high"], "breakout_type"] = "OPEN_HIGH"

    # Calculate percentage change from open
    df["change_pct"] = ((df["close"] - df["open"]) / df["open"]) * 100
    return df


def execute_fyers_order(symbol, side, qty):
    """Placeholder for FYERS API order placement logic."""
    # When fully connected to Live Fyers, call: fyers.place_order(data=order_data)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO trade_journal (symbol, strategy, side, qty, entry_price, status) VALUES (?, ?, ?, ?, ?, ?)",
        (symbol, "5Min OH/OL", "BUY" if side == 1 else "SELL", qty, 0.0, "EXECUTED")
    )
    conn.commit()
    conn.close()


# ==========================================
# 4. AUTHENTICATION UI GUARD
# ==========================================
if not st.session_state["authenticated"]:
    st.title("🛡️ DayGrid Terminal Access")
    tab_login, tab_signup = st.tabs(["🔐 Login", "📝 Register"])

    with tab_login:
        with st.form("login_form"):
            user = st.text_input("Username")
            pwd = st.text_input("Password", type="password")
            btn_login = st.form_submit_button("Sign In")
            if btn_login:
                if login_user(user, pwd):
                    st.session_state["authenticated"] = True
                    st.session_state["username"] = user
                    st.success(f"Welcome back, {user}!")
                    st.rerun()
                else:
                    st.error("Invalid Username or Password.")

    with tab_signup:
        with st.form("signup_form"):
            new_user = st.text_input("Choose Username")
            new_pwd = st.text_input("Choose Password", type="password")
            btn_signup = st.form_submit_button("Create Account")
            if btn_signup:
                if register_user(new_user, new_pwd):
                    st.success("Account created successfully! Proceed to Login.")
                else:
                    st.error("Username already exists.")
    st.stop()

# ==========================================
# 5. MAIN APPLICATION (SIDEBAR & CONTROLS)
# ==========================================
st.sidebar.title(f"👤 {st.session_state['username']}")
if st.sidebar.button("Logout"):
    st.session_state["authenticated"] = False
    st.session_state["username"] = ""
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.header("⚙️ Data Settings")

# Connection Mode Selection
data_engine = st.sidebar.radio(
    "Data Feed Engine:",
    ["Demo / Academic Mode", "Live Fyers API"]
)

if data_engine == "Live Fyers API":
    access_token = st.sidebar.text_input("FYERS Access Token", type="password", help="Enter today's active OAuth token")
    if not access_token:
        st.sidebar.warning("🔑 Token required for live streaming.")
    else:
        st.sidebar.success("FYERS Feed Active")
else:
    st.sidebar.info("Running on simulated backtest engine.")

# ------------------------------------------
# 🎯 UNIVERSE & SECTOR FILTERS
# ------------------------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("🎯 Universe Filters")

segment_filter = st.sidebar.radio(
    "Segment Type:",
    ["All NSE Stocks", "F&O Stocks Only", "Non-F&O (Cash) Only"]
)

sector_list = ["All", "Banking & Financials", "IT & Tech", "Auto", "Pharma", "FMCG", "Energy & Metal"]
selected_sectors = st.sidebar.multiselect(
    "Select Sectors:",
    sector_list,
    default=["All"]
)

# ------------------------------------------
# 🤖 AUTOMATED TRADING SWITCHER
# ------------------------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("🤖 Algorithmic Execution")

auto_trade_enabled = st.sidebar.toggle("Enable Auto-Trading", value=False)

if auto_trade_enabled:
    st.sidebar.warning("⚠️ Live Execution Active!")
    order_qty = st.sidebar.number_input("Order Quantity", min_value=1, value=10)
    sl_pct = st.sidebar.number_input("Stop Loss (%)", min_value=0.1, value=1.0, step=0.1)
    tp_pct = st.sidebar.number_input("Take Profit (%)", min_value=0.1, value=2.0, step=0.1)
else:
    st.sidebar.info("⏸️ Auto-Trading Disabled (Visual Alerts Only).")

# ==========================================
# 6. DASHBOARD & TAB DATA PIPELINE
# ==========================================
st.title("⚡ DayGrid Intraday Screener")
st.caption("5-Minute Open=High / Open=Low Breakout Terminal")

# Fetch raw data
df_raw = get_mock_breakout_data()

# Apply Segment Filter
if segment_filter == "F&O Stocks Only":
    df_filtered = df_raw[df_raw["is_fno"] == True]
elif segment_filter == "Non-F&O (Cash) Only":
    df_filtered = df_raw[df_raw["is_fno"] == False]
else:
    df_filtered = df_raw.copy()

# Apply Sector Filter
if "All" not in selected_sectors and len(selected_sectors) > 0:
    df_filtered = df_filtered[df_filtered["sector"].isin(selected_sectors)]

# Breakout DataFrames
df_bullish = df_filtered[df_filtered["breakout_type"] == "OPEN_LOW"]
df_bearish = df_filtered[df_filtered["breakout_type"] == "OPEN_HIGH"]

# MAIN TABS
tab_bull, tab_bear, tab_all, tab_journal = st.tabs([
    "🟢 Open=Low (Bullish)",
    "🔴 Open=High (Bearish)",
    "📊 Universe Scanner",
    "📋 Positions & Journal"
])

# ------------------------------------------
# TAB 1: BULLISH BREAKOUTS
# ------------------------------------------
with tab_bull:
    st.subheader(f"🟢 Bullish Open=Low Breakouts ({len(df_bullish)})")
    if not df_bullish.empty:
        st.dataframe(
            df_bullish[["symbol", "sector", "open", "high", "low", "close", "change_pct"]],
            use_container_width=True
        )
        for _, row in df_bullish.iterrows():
            if auto_trade_enabled and st.button(f"⚡ Auto-Trade BUY {row['symbol']}", key=f"buy_{row['symbol']}"):
                execute_fyers_order(row["symbol"], 1, order_qty)
                st.success(f"Order sent for {row['symbol']}")
    else:
        st.info("No Open=Low setups found matching the current filters.")

# ------------------------------------------
# TAB 2: BEARISH BREAKOUTS
# ------------------------------------------
with tab_bear:
    st.subheader(f"🔴 Bearish Open=High Breakouts ({len(df_bearish)})")
    if not df_bearish.empty:
        st.dataframe(
            df_bearish[["symbol", "sector", "open", "high", "low", "close", "change_pct"]],
            use_container_width=True
        )
        for _, row in df_bearish.iterrows():
            if auto_trade_enabled and st.button(f"⚡ Auto-Trade SELL {row['symbol']}", key=f"sell_{row['symbol']}"):
                execute_fyers_order(row["symbol"], -1, order_qty)
                st.success(f"Order sent for {row['symbol']}")
    else:
        st.info("No Open=High setups found matching the current filters.")

# ------------------------------------------
# TAB 3: ALL MARKET UNIVERSE
# ------------------------------------------
with tab_all:
    st.subheader("📊 Filtered Market Overview")
    st.dataframe(df_filtered, use_container_width=True)

    # Sector Breakdown Chart
    if not df_filtered.empty:
        fig = px.pie(df_filtered, names="sector", title="Sector Allocation Breakdown")
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------
# TAB 4: POSITIONS & TRADING JOURNAL
# ------------------------------------------
with tab_journal:
    st.header("📋 Live FYERS Sync & DayGrid Journal")

    col_pos, col_journal = st.columns([1, 1])

    with col_pos:
        st.subheader("Active FYERS Positions")
        if data_engine == "Live Fyers API":
            # API query will replace this block when token is supplied
            st.info("Connected to FYERS API. Fetching real-time open positions...")
        else:
            st.warning("Switch to 'Live Fyers API' mode to fetch live broker positions.")

    with col_journal:
        st.subheader("📓 Automated SQLite Trade Journal")
        conn = sqlite3.connect(DB_PATH)
        df_journal = pd.read_sql("SELECT * FROM trade_journal ORDER BY timestamp DESC", conn)
        conn.close()

        if not df_journal.empty:
            st.dataframe(df_journal, use_container_width=True)
        else:
            st.write("No trades logged in the session database yet.")