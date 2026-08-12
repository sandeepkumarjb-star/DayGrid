# 📄 DayGrid Technical Report & Architecture Specification

> **Evaluation Deliverable 4**: Technical Report  
> **Project**: DayGrid Real-Time Intraday Stock Scanner & Voice AI Terminal  
> **Author**: Sandeepkumar J B | **Program**: Generative AI & Agentic AI Program (BIA)

---

## 1. System Architecture & Data Flow

DayGrid is architected as an asynchronous, low-latency market scanner and conversational analytics terminal built using Python and Streamlit.

```text
┌────────────────┐     30s Polling     ┌────────────────────────┐
│ Fyers API v3   │ ──────────────────► │ Quantitative Engine    │
│ (OAuth 2.0)    │                     │ (Strat 1 & Strat 2)    │
└───────┬────────┘                     └───────────┬────────────┘
        │                                          │
        ▼                                          ▼
┌────────────────┐                     ┌────────────────────────┐
│ Streamlit UI   │                     │ Telegram Webhooks      │
│ (Custom CSS)   │                     │ (State Deduplication)  │
└───────┬────────┘                     └───────────┬────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────────┐
│                    Voice AI Pipeline                          │
│ Microphone ──► Whisper STT ──► Groq LLM ──► gTTS Voice Synthesis│
└───────────────────────────────────────────────────────────────┘

🧠 Core Subsystems
Broker Data Ingestion: Authenticates via Fyers OAuth 2.0 and requests historical/live tick data using fyers-apiv3.

Auto-Scan Scheduler: Employs streamlit-autorefresh to trigger 30-second background scans across configured watchlists without causing UI flickering.

Notification Layer: Formats strategy breakouts into structured Markdown alerts pushed to Telegram webhooks.

Voice Processing Pipeline: Leverages Whisper AI for speech-to-text, Groq (LLM) for technical analysis, and gTTS for text-to-speech audio rendering.

2. Quantitative Strategy Engine Mechanics
Strategy 1: 1-Min Gap Breakout Engine
Calculates opening price dispersion relative to previous day close and tracks 1-minute candle high/low range breaking points.

Gap Formula: Gap % = ((Open_today - Close_prev) / Close_prev) * 100

Long Condition: Price_current > High_1min_candle AND Gap % > 0.3%

Short Condition: Price_current < Low_1min_candle AND Gap % < -0.3%

Strategy 2: 3-Min 33 EMA Channel Engine
Multi-indicator trend confirmation requiring triple alignment across EMA boundaries, VWAP, and RSI momentum.

33 EMA Envelope:

EMA_high = 33-period EMA calculated on High Prices

EMA_low  = 33-period EMA calculated on Low Prices

VWAP Filter:

VWAP = Sum(Typical Price * Volume) / Sum(Volume)

Typical Price = (High + Low + Close) / 3

RSI Filter:

RSI = 3-period Relative Strength Index

Long Signal Criteria: Close > EMA_high AND Close > VWAP AND RSI > 55

Short Signal Criteria: Close < EMA_low AND Close < VWAP AND RSI < 45

3. Voice AI Analytics & Grounding Framework
Speech-to-Text & Text-to-Speech
STT: Microphone input converted to raw audio buffer and transcribed via Whisper AI.

TTS: Response string converted into MP3 audio via gTTS and streamed through HTML5 <audio> elements in Streamlit.

Prompt System Design & Anti-Hallucination Enforcements
The system prompt grounds the LLM strictly on injected OHLC parameters:
SYSTEM PROMPT:
You are an expert intraday technical analyst for DayGrid.
Analyse the provided stock metrics (Gap %, 1-Min High/Low, VWAP, 33 EMA, RSI).
STRICT RULES:
1. Only state facts based on the provided JSON variables.
2. If any required variable (High, Low, VWAP, RSI) is missing or None, state: "Data insufficient for full analysis."
3. Do not predict future prices or make financial guarantees.

4. System Limitations & Future Scope
Limitations
REST API Polling: Relies on 30-second polling rather than continuous WebSocket streams due to Streamlit execution loops.

Session Token Lifecycle: Fyers access tokens expire daily, requiring manual daily login re-authentication.

Future Scope
WebSocket Integration: Transitioning tick data streaming to dedicated background thread workers.

Multi-Broker Routing: Abstracting order execution to support Zerodha Kite and Angel One APIs.

Automated Risk Management: Adding dynamic position-sizing based on portfolio account balance and trailing stop losses.