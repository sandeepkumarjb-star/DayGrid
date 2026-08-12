import os
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from dotenv import load_dotenv, set_key
from streamlit_autorefresh import st_autorefresh

from fyers_apiv3 import fyersModel
from fyers_handler import fetch_symbol_1m_data
from strategy import evaluate_strategy_1_gap_breakout, evaluate_strategy_2_33ema_channel
from ai_analyst import fetch_stock_day_summary, analyze_stock_with_ai, transcribe_audio_with_whisper, \
    generate_audio_speech
from telegram_alert import send_telegram_alert, play_alert_sound

DOTENV_PATH = ".env"
load_dotenv(DOTENV_PATH)

st.set_page_config(page_title="DayGrid Intraday & AI Analytics", layout="wide")

# -------------------------------------------------------------
# CSS FIX: AGGRESSIVELY DISABLE ALL STREAMLIT DIMMING / OPACITY
# -------------------------------------------------------------
st.markdown(
    """
    <style>
    /* Prevent overall page dimming during reruns */
    .stApp, .stApp * {
        opacity: 1 !important;
        filter: none !important;
        transition: none !important;
    }

    /* Target Streamlit's specific 'running' stale elements */
    [data-st-mode="running"], 
    [data-testid="stAppViewContainer"],
    .stMainBlockContainer,
    div[data-testid="stVerticalBlock"] {
        opacity: 1 !important;
        filter: none !important;
    }

    /* Target audio, widget, and card containers specifically */
    div[data-baseweb="card"], 
    .element-container, 
    .stAudio {
        opacity: 1 !important;
        filter: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# Initialize Session State Variables
if "sent_alerts" not in st.session_state:
    st.session_state["sent_alerts"] = set()
if "ai_analysis_result" not in st.session_state:
    st.session_state["ai_analysis_result"] = None
if "ai_summary_metrics" not in st.session_state:
    st.session_state["ai_summary_metrics"] = None
if "last_processed_audio" not in st.session_state:
    st.session_state["last_processed_audio"] = None
if "current_user_query" not in st.session_state:
    st.session_state[
        "current_user_query"] = "Summarize gap status, Strat 1 bounds, Strat 2 channel alignment, key levels, and actionable trigger."

# -------------------------------------------------------------
# SIDEBAR: FYERS AUTHENTICATION & GLOBAL CONTROLS
# -------------------------------------------------------------
with st.sidebar:
    st.title("🔑 Control Panel")
    st.divider()

    st.subheader("1. Fyers Authentication")

    client_id = os.getenv("FYERS_CLIENT_ID")
    secret_key = os.getenv("FYERS_SECRET_KEY")
    redirect_uri = os.getenv("FYERS_REDIRECT_URI")
    current_access_token = os.getenv("FYERS_ACCESS_TOKEN")

    if not client_id or not secret_key or not redirect_uri:
        st.error("Missing credentials in .env file! Check CLIENT_ID, SECRET_KEY, and REDIRECT_URI.")
    else:
        try:
            session = fyersModel.SessionModel(
                client_id=client_id,
                secret_key=secret_key,
                redirect_uri=redirect_uri,
                response_type="code",
                grant_type="authorization_code"
            )
            login_url = session.generate_authcode()

            st.markdown(
                f'<a href="{login_url}" target="_blank" style="display: inline-block; width: 100%; text-align: center; padding: 10px; background-color: #ff4b4b; color: white; text-decoration: none; border-radius: 8px; font-weight: bold; margin-bottom: 10px;">🔗 Click Here to Login to Fyers</a>',
                unsafe_allow_html=True
            )
        except Exception as e:
            st.error(f"Error generating login URL: {e}")

    auth_code_input = st.text_input("Step 2: Paste Auth Code Here:", type="password",
                                    help="Paste the auth_code parameter from the redirected URL.")

    if st.button("🚀 Step 3: Generate Token", use_container_width=True):
        if not auth_code_input.strip():
            st.warning("Please paste the auth code first.")
        else:
            try:
                session = fyersModel.SessionModel(
                    client_id=client_id,
                    secret_key=secret_key,
                    redirect_uri=redirect_uri,
                    response_type="code",
                    grant_type="authorization_code"
                )
                session.set_token(auth_code_input.strip())
                response = session.generate_token()

                if isinstance(response, dict) and response.get("s") == "ok":
                    new_token = response.get("access_token")
                    set_key(DOTENV_PATH, "FYERS_ACCESS_TOKEN", new_token)
                    st.success("✅ Token generated & saved to .env!")
                    st.rerun()
                else:
                    st.error(f"Failed to generate token: {response}")
            except Exception as e:
                st.error(f"Authentication Error: {str(e)}")

    if current_access_token and client_id:
        try:
            fyers_test = fyersModel.FyersModel(client_id=client_id, token=current_access_token, is_async=False,
                                               log_path="")
            profile_response = fyers_test.get_profile()

            if isinstance(profile_response, dict) and profile_response.get("s") == "ok":
                user_name = profile_response.get("data", {}).get("name", "Connected User")
                fy_id = profile_response.get("data", {}).get("fy_id", "")
                st.success(f"🟢 Connected: **{user_name}** ({fy_id})")
            else:
                st.error("🔴 Token Expired / Invalid. Please Login again.")
        except Exception:
            st.error("🔴 Failed to verify connection with Fyers.")
    else:
        st.caption("🔴 Access Token Missing")

    st.divider()

    st.subheader("2. Scanner Settings")
    auto_refresh = st.toggle("🔄 Auto-Scan (30s)", value=True)
    enable_notifications = st.toggle("🔔 Audio & Telegram Alerts", value=True)

    st.divider()
    st.subheader("3. Execution Controls")
    auto_trading_enabled = st.toggle("⚡ Auto-Trading (Execute Orders)", value=False)
    order_qty = st.number_input("Default Order Quantity (Shares):", min_value=1, max_value=10000, value=10, step=1)

    if auto_trading_enabled:
        st.warning("⚠️ Auto-Trading ACTIVE: Signals will submit live orders to Fyers!")
    else:
        st.caption("🔒 Auto-Trading Disabled (Paper/Scanner Mode)")

# -------------------------------------------------------------
# MAIN APP HEADER & LIVE CLOCK
# -------------------------------------------------------------
st.title("⚡ DayGrid Intraday Trading & AI Stock Analytics Terminal")

clock_html = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { margin: 0; padding: 0; background-color: transparent; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        .clock-card {
            background: linear-gradient(135deg, #0e1117 0%, #1a1f2c 100%);
            border: 1px solid #2d3748; border-left: 4px solid #ff4b4b;
            padding: 10px 18px; border-radius: 10px;
            display: flex; justify-content: space-between; align-items: center;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3); color: white;
        }
        .status-title { font-size: 11px; color: #a0aec0; text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }
        .status-badge { font-size: 14px; font-weight: bold; color: #00e676; margin-top: 2px; }
        .clock-time { font-size: 20px; font-weight: 800; color: #ffffff; font-family: 'Courier New', Courier, monospace; }
        .clock-date { font-size: 12px; color: #cbd5e0; font-weight: 500; }
    </style>
</head>
<body>
    <div class="clock-card">
        <div>
            <div class="status-title">Market Session Status</div>
            <div class="status-badge">🟢 LIVE INTRADAY SESSION</div>
        </div>
        <div style="text-align: right;">
            <div id="live-clock" class="clock-time">--:--:-- --</div>
            <div id="live-date" class="clock-date">--------------------</div>
        </div>
    </div>
    <script>
        function updateClock() {
            const now = new Date();
            const timeOptions = { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true, timeZone: 'Asia/Kolkata' };
            const dateOptions = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Kolkata' };
            document.getElementById('live-clock').innerText = now.toLocaleTimeString('en-IN', timeOptions);
            document.getElementById('live-date').innerText = now.toLocaleDateString('en-IN', dateOptions);
        }
        setInterval(updateClock, 1000);
        updateClock();
    </script>
</body>
</html>
"""

components.html(clock_html, height=75)

fyers_token = os.getenv("FYERS_ACCESS_TOKEN")
client_id = os.getenv("FYERS_CLIENT_ID")

if not fyers_token or not client_id:
    st.info("👈 Please complete Fyers Login in the left sidebar panel to start scanning market data.")
    st.stop()

fyers = fyersModel.FyersModel(client_id=client_id, token=fyers_token, is_async=False, log_path="")

tab1, tab2 = st.tabs(["📡 Live Market Scanner", "🤖 AI Stock Analyst"])

# -------------------------------------------------------------
# TAB 1: LIVE MARKET SCANNER (REFRESH ISOLATED HERE)
# -------------------------------------------------------------
with tab1:
    st.subheader("Live Strategy Scanner")

    WATCHLIST = ["RELIANCE", "LT", "INFY", "TCS", "HDFCBANK", "ICICIBANK", "SBIN", "BHARTIARTL"]

    selected_strategy = st.radio(
        "Select Strategy:",
        options=["Strategy 1 (1-Min Gap Breakout)", "Strategy 2 (3-Min 33 EMA + VWAP + RSI)", "Run Both Strategies"],
        horizontal=True
    )

    # ⏱️ Refresh timer triggers ONLY inside Tab 1
    if auto_refresh:
        count = st_autorefresh(interval=30 * 1000, key="market_scanner_30s")
        st.caption(f"⏱️ Auto-scanning active (Refresh count: {count})")

    run_scan = st.button("🚀 Scan Live Market Now", use_container_width=True)

    if run_scan or auto_refresh:
        signals = []
        new_signal_detected = False
        progress_bar = st.progress(0)

        for idx, sym in enumerate(WATCHLIST):
            df_1m, prev_close, err = fetch_symbol_1m_data(fyers, sym)

            if df_1m is not None and not df_1m.empty:
                if selected_strategy in ["Strategy 1 (1-Min Gap Breakout)", "Run Both Strategies"]:
                    s1_res = evaluate_strategy_1_gap_breakout(df_1m, prev_close)
                    if s1_res["signal"] in ["BUY", "SELL"]:
                        sig_dict = {
                            "Symbol": sym,
                            "Strategy": "1-Min Gap Breakout",
                            "Signal": f"🟢 {s1_res['signal']}" if s1_res['signal'] == "BUY" else f"🔴 {s1_res['signal']}",
                            "Entry Price": f"₹{s1_res['entry_price']:.2f}",
                            "Stop Loss": f"₹{s1_res['stop_loss']:.2f}",
                            "Reason": s1_res["reason"]
                        }
                        signals.append(sig_dict)

                        alert_key = f"{sym}_S1_{s1_res['signal']}_{s1_res['entry_price']:.2f}"
                        if alert_key not in st.session_state["sent_alerts"]:
                            st.session_state["sent_alerts"].add(alert_key)
                            new_signal_detected = True

                            if auto_trading_enabled:
                                try:
                                    side_code = 1 if s1_res['signal'] == "BUY" else -1
                                    order_data = {
                                        "symbol": f"NSE:{sym}-EQ",
                                        "qty": order_qty,
                                        "type": 2,
                                        "side": side_code,
                                        "productType": "INTRADAY",
                                        "limitPrice": 0,
                                        "stopPrice": 0,
                                        "validity": "DAY"
                                    }
                                    order_res = fyers.place_order(data=order_data)
                                    st.toast(f"⚡ Live Order Placed for {sym}: {order_res}", icon="💸")
                                except Exception as e:
                                    st.error(f"Execution Error for {sym}: {e}")

                            if enable_notifications:
                                send_telegram_alert(
                                    sym, "1-Min Gap Breakout", sig_dict["Signal"],
                                    sig_dict["Entry Price"], sig_dict["Stop Loss"], sig_dict["Reason"]
                                )

                if selected_strategy in ["Strategy 2 (3-Min 33 EMA + VWAP + RSI)", "Run Both Strategies"]:
                    s2_res = evaluate_strategy_2_33ema_channel(df_1m)
                    if s2_res["signal"] in ["BUY", "SELL"]:
                        sig_dict = {
                            "Symbol": sym,
                            "Strategy": "3-Min 33 EMA Channel",
                            "Signal": f"🟢 {s2_res['signal']}" if s2_res['signal'] == "BUY" else f"🔴 {s2_res['signal']}",
                            "Entry Price": f"₹{s2_res['entry_price']:.2f}",
                            "Stop Loss": f"₹{s2_res['stop_loss']:.2f}",
                            "Reason": s2_res["reason"]
                        }
                        signals.append(sig_dict)

                        alert_key = f"{sym}_S2_{s2_res['signal']}_{s2_res['entry_price']:.2f}"
                        if alert_key not in st.session_state["sent_alerts"]:
                            st.session_state["sent_alerts"].add(alert_key)
                            new_signal_detected = True

                            if auto_trading_enabled:
                                try:
                                    side_code = 1 if s2_res['signal'] == "BUY" else -1
                                    order_data = {
                                        "symbol": f"NSE:{sym}-EQ",
                                        "qty": order_qty,
                                        "type": 2,
                                        "side": side_code,
                                        "productType": "INTRADAY",
                                        "limitPrice": 0,
                                        "stopPrice": 0,
                                        "validity": "DAY"
                                    }
                                    order_res = fyers.place_order(data=order_data)
                                    st.toast(f"⚡ Live Order Placed for {sym}: {order_res}", icon="💸")
                                except Exception as e:
                                    st.error(f"Execution Error for {sym}: {e}")

                            if enable_notifications:
                                send_telegram_alert(
                                    sym, "3-Min 33 EMA Channel", sig_dict["Signal"],
                                    sig_dict["Entry Price"], sig_dict["Stop Loss"], sig_dict["Reason"]
                                )

            progress_bar.progress((idx + 1) / len(WATCHLIST))

        progress_bar.empty()

        if new_signal_detected and enable_notifications:
            play_alert_sound()
            st.toast("🔔 New signal detected & sent to Telegram!", icon="⚡")

        if signals:
            st.success(f"🎯 Found {len(signals)} Active Signal(s)!")
            st.dataframe(pd.DataFrame(signals), use_container_width=True)
        else:
            st.info("⚪ No actionable breakout or breakdown signals triggered across the watchlist.")

# -------------------------------------------------------------
# TAB 2: AI STOCK ANALYST
# -------------------------------------------------------------
with tab2:
    st.subheader("🔍 Search & Analyze Any Stock")

    col_sym, col_tts = st.columns([3, 1])
    with col_sym:
        def on_symbol_change():
            st.session_state["ai_analysis_result"] = None
            st.session_state["ai_summary_metrics"] = None


        symbol_input = st.selectbox(
            "Select Stock Symbol:",
            WATCHLIST,
            key="selected_ai_symbol",
            on_change=on_symbol_change
        )

    with col_tts:
        enable_tts = st.toggle("🔊 Read Analysis Aloud", value=True)

    st.markdown("#### 🎙️ Voice Input & Query")
    audio_input = st.audio_input("Record your question (Click mic to speak):")

    trigger_auto_analyze = False

    if audio_input is not None:
        # Detect if this is a new recording
        if audio_input != st.session_state["last_processed_audio"]:
            with st.spinner("Transcribing your voice query using Whisper AI..."):
                transcribed_text = transcribe_audio_with_whisper(audio_input)
                st.session_state["current_user_query"] = transcribed_text
                st.session_state["last_processed_audio"] = audio_input
                st.session_state["ai_analysis_result"] = None
                st.session_state["ai_summary_metrics"] = None
                trigger_auto_analyze = True

            st.success(f"🎙️ Transcribed: **\"{transcribed_text}\"**")

    user_query = st.text_input("Ask AI Analyst:", value=st.session_state["current_user_query"], key="ai_text_input_box")

    manual_analyze_click = st.button("🔎 Fetch Data & Analyze", use_container_width=True)

    # Trigger analysis if button clicked OR if a new voice recording came in
    if manual_analyze_click or trigger_auto_analyze:
        query_to_send = user_query if manual_analyze_click else st.session_state["current_user_query"]

        with st.spinner(f"Fetching live candles for {symbol_input} and computing indicators..."):
            summary, err = fetch_stock_day_summary(fyers, symbol_input)

        if err:
            st.error(err)
            st.session_state["ai_analysis_result"] = None
            st.session_state["ai_summary_metrics"] = None
        else:
            with st.spinner(f"Generating AI assessment for {symbol_input}..."):
                ai_response = analyze_stock_with_ai(summary, query_to_send)
                st.session_state["ai_summary_metrics"] = summary
                st.session_state["ai_analysis_result"] = ai_response

    # Display Assessment & Audio Narration
    if st.session_state["ai_summary_metrics"] and st.session_state["ai_analysis_result"]:
        summary = st.session_state["ai_summary_metrics"]
        ai_response = st.session_state["ai_analysis_result"]

        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### ⚡ Strategy 1: Open & Gap")
            st.metric("Open Price", f"₹{summary['open_price']:.2f}")
            st.metric("Prev Close", f"₹{summary['prev_close']:.2f}", delta=f"{summary['gap_pct']:+.2f}%")
            st.write(
                f"**Candle 1:** {summary['candle_1m']['type']} (H: ₹{summary['candle_1m']['high']:.2f} | L: ₹{summary['candle_1m']['low']:.2f})")

        with c2:
            st.markdown("#### 📊 Strategy 2: 33 EMA & VWAP")
            s2 = summary.get('strat2', {})
            st.write(f"**3-Min Close:** ₹{s2.get('latest_close', 0):.2f}")
            st.write(f"**33 EMA Channel:** High ₹{s2.get('ema_33_high', 0):.2f} | Low ₹{s2.get('ema_33_low', 0):.2f}")
            st.write(f"**VWAP:** ₹{s2.get('vwap', 0):.2f} | **RSI(33):** {s2.get('rsi_33', 0):.2f}")

        st.divider()
        st.markdown(f"### 🤖 Key Intraday Summary for {summary['symbol']}\n\n{ai_response}")

        # Audio Playback (Strictly No Autoplay & No Loop)
        if enable_tts:
            with st.spinner("Generating audio narration..."):
                audio_file_path = generate_audio_speech(ai_response)
                if audio_file_path and os.path.exists(audio_file_path):
                    st.audio(audio_file_path, format="audio/mp3", autoplay=False, loop=False)
                else:
                    st.warning("⚠️ Audio narration could not be generated.")