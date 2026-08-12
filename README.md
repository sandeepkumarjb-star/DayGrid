# ⚡ DayGrid: Real-Time Intraday Stock Scanner & Voice AI Terminal

> **Autonomous Multi-Strategy Breakout Engine with Conversational Voice Analytics**  
> *Capstone Project — Generative AI & Agentic AI Program*  
> **Author:** Sandeepkumar J B | **Institution:** Boston Institute of Analytics

---

## 📑 Table of Contents
1. [Overview & Problem Statement](#-overview--problem-statement)
2. [Key Architecture & Data Flow](#-key-architecture--data-flow)
3. [Prerequisites & Requirements](#-prerequisites--requirements)
4. [Step-by-Step Installation & Setup Guide](#-step-by-step-installation--setup-guide)
5. [Environment Variables Configuration](#-environment-variables-configuration)
6. [How to Run & Launch the Application](#-how-to-run--launch-the-application)
7. [In-Depth Feature Walkthrough & Operating Guide](#-in-depth-feature-walkthrough--operating-guide)
8. [Strategy Engine Mechanics](#-strategy-engine-mechanics)
9. [Safety Guardrails & Risk Management](#-safety-guardrails--risk-management)
10. [Troubleshooting & FAQs](#-troubleshooting--faqs)

---

## 📌 Overview & Problem Statement

Active day traders face **context fatigue** and **execution delay** when manually tracking technical indicators across dozens of stocks simultaneously.

**DayGrid** solves this by delivering an end-to-end autonomous terminal that:
1. **Scans** liquid stocks every 30 seconds across dual quantitative breakout strategies.
2. **Alerts** traders via instant Telegram webhooks with pre-formatted trade parameters (Entry, Stop Loss, Reasoning).
3. **Analyzes** market data conversationally via a Voice AI Analyst, allowing hands-free queries using natural speech.

---

## 🏗️ Key Architecture & Data Flow

```text
┌────────────────┐     30s Auto-Scan     ┌────────────────────────┐
│ Fyers API v3   │ ────────────────────► │ Quantitative Engine    │
│ (Live Ticks)   │                       │ (Strat 1 & Strat 2)    │
└───────┬────────┘                       └───────────┬────────────┘
        │                                            │
        ▼                                            ▼
┌────────────────┐                       ┌────────────────────────┐
│ Streamlit UI   │                       │ Telegram Alert Network │
│ Dashboard      │                       │ (st.session_state)     │
└───────┬────────┘                       └────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Voice AI Pipeline                          │
│ Microphone ──► Whisper STT ──► Groq/LLM Engine ──► gTTS Voice  │
└─────────────────────────────────────────────────────────────────┘

⚙️ Prerequisites & Requirements
Before setting up DayGrid, ensure your machine has:

Python: Version 3.10 or higher installed.

Git: Installed and configured on your system.

Fyers API Credentials: Active Fyers trading account with API v3 app credentials.

Telegram Bot: A Telegram bot token and chat ID for webhook notifications.

Groq API Key: API key for LLM-based technical analysis.

🚀 Step-by-Step Installation & Setup Guide
Follow these exact steps to clone, configure, and launch the terminal from your computer terminal or PyCharm environment.

Step 1: Clone the Repository
Open your terminal or command prompt and run:git clone [https://github.com/YOUR_GITHUB_USERNAME/DayGrid.git](https://github.com/YOUR_GITHUB_USERNAME/DayGrid.git)
cd DayGrid

Step 2: Create a Virtual Environment
Isolate your Python dependencies using a virtual environment:

Windows (Command Prompt / PowerShell):python -m venv .venv
.venv\Scripts\activate

Step 3: Install Required Libraries
Install all necessary packages specified in requirements.txt:
pip install --upgrade pip
pip install -r requirements.txt

🔐 Environment Variables Configuration
To run the application safely without hardcoding secrets, create a .env file in the project root directory.

Create a file named .env in the root folder.

Paste the following configuration block into your .env file and replace the placeholder strings with your actual keys:
# Fyers Broker Credentials
FYERS_CLIENT_ID="XX12345-100"
FYERS_SECRET_KEY="your_fyers_secret_key"
FYERS_REDIRECT_URI="[https://trade.fyers.in/api-login/pop-up-successful.html](https://trade.fyers.in/api-login/pop-up-successful.html)"

# Telegram Bot Credentials
TELEGRAM_BOT_TOKEN="123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ"
TELEGRAM_CHAT_ID="987654321"

# LLM Credentials
GROQ_API_KEY="gsk_your_groq_api_key_here"

🖥️ How to Run & Launch the Application
Once dependencies and .env keys are configured, start the Streamlit terminal:streamlit run app.py
Streamlit will initialize the server and automatically open a web browser tab at http://localhost:8501.

If the browser tab does not open automatically, copy and paste the Local URL printed in your terminal.

📖 In-Depth Feature Walkthrough & Operating GuidePhase 1: Authentication & ConnectionExpand the Control Panel in the left sidebar.Under 1. Fyers Authentication, click "Click Here to Login to Fyers".Complete the broker login in the browser popup and copy the authorization code from the redirect URL.Paste the auth code into Step 2: Paste Auth Code Here and click Step 3: Generate Token.Once authenticated, the status banner will switch to LIVE INTRADAY SESSION.Phase 2: Live Market Auto-ScanningUnder 2. Scanner Settings in the sidebar, enable the Auto-Scan (30s) toggle.In the main tab (Live Market Scanner), choose your scan mode:Strategy 1 (1-Min Gap Breakout)Strategy 2 (3-Min 33 EMA + VWAP + RSI)Run Both StrategiesClick Scan Live Market Now or wait 30 seconds for the engine to auto-refresh background tick streams.Active signals will populate in the results table showing Symbol, Signal Type (BUY/SELL), Entry Price, Stop Loss, and Strategy Reason.Phase 3: Instant Telegram Webhook AlertsEnsure Audio & Telegram Alerts toggle is enabled in the sidebar.When a strategy condition is triggered during a 30-second scan cycle, DayGrid formats an alert card and dispatches it immediately to your connected Telegram channel.Deduplication Engine: Built-in st.session_state tracking ensures you never receive duplicate alert spam for the same stock on consecutive scan cycles.Phase 4: Conversational Voice AI Analyst (Tab 2)Switch to the AI Stock Analyst tab in the main interface.Select a stock symbol from the dropdown list (e.g., RELIANCE).Click the Microphone widget under Voice Input & Query and speak your question aloud (e.g., "Summarize gap status, strategy bounds, and key support levels").Automated Pipeline Execution:Whisper AI transcribes your audio into text instantly.Groq LLM processes live OHLC parameters and provides a grounded, bulleted summary.gTTS (Google Text-to-Speech) synthesizes the summary into audio and plays the audio narration back hands-free.📊 Strategy Engine MechanicsStrategy 1: 1-Min Gap BreakoutLogic: Evaluates whether the opening 1-minute candle gapped up or down relative to the previous day's closing price.Buy Trigger: Current Price $> 1\text{-Min Candle High}$.Sell Trigger: Current Price $< 1\text{-Min Candle Low}$.Strategy 2: 3-Min 33 EMA ChannelLogic: Multi-indicator trend confirmation system evaluating alignment across three technical indicators:33 EMA Envelope: Measures price relative to the 33 EMA High/Low channel boundaries.VWAP Alignment: Price must trade above VWAP for long entries or below for short entries.RSI Momentum: RSI (3-min) must be $> 55$ for Longs or $< 45$ for Shorts.🛡️ Safety Guardrails & Risk ManagementPaper Mode Default: Execution controls default to Auto-Trading Disabled (Paper/Scanner Mode) to safeguard capital against unintended real-world orders.Execution Limit Rules: Custom order quantity inputs restrict auto-order sizes when live execution mode is intentionally engaged.LLM Grounding & Anti-Hallucination: System prompts enforce strict refusal boundaries. If required OHLC metrics are omitted or market data is incomplete, the LLM flags missing variables explicitly rather than estimating values.❓ Troubleshooting & FAQsQ1: "Authentication failed / Token expired"Solution: Fyers OAuth tokens expire daily. Click Step 1: Click Here to Login to Fyers in the sidebar to generate a fresh auth code and token at the start of each trading session.Q2: "Microphone recording isn't transcribing"Solution: Ensure browser permissions allow microphone access for localhost:8501. Check that your GROQ_API_KEY is correctly set in .env.Q3: "I am getting duplicate alerts on Telegram"Solution: Verify that st.session_state persistence is active and that streamlit-autorefresh is not being manually reloaded out of sync.👨‍💻 Author & Project CreditsDeveloper: Sandeepkumar J BCourse: Generative AI & Agentic AI Certification ProgramInstitution: Boston Institute of Analytics (BIA)