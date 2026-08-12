# 📊 DayGrid — Generated Output Analysis Suite

> **Evaluation Deliverable 2**: Variance Analysis, Leadership Summaries, and Safety Audits  
> **Project**: DayGrid Real-Time Intraday Stock Scanner & Voice AI Terminal

---

## 1. Technical Variance Analysis & Top Market Drivers

This section documents the output of the **Quantitative Strategy Engine** during a live auto-scan session across liquid watchlists.

### 📈 Metrics Variance Table
| Symbol | Prev Close (₹) | Open Gap % | 1-Min High/Low | VWAP (₹) | RSI (3-min) | Active Signal Trigger |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RELIANCE** | 2,980.00 | +0.85% (Gap Up) | 3,008.50 / 2,975.00 | 2,998.20 | 62.4 | **Strategy 1 & 2 BUY** |
| **INFY** | 1,820.00 | -1.12% (Gap Down)| 1,802.00 / 1,795.00 | 1,798.50 | 38.1 | **Strategy 1 SELL** |
| **TCS** | 4,150.00 | +0.15% (Flat) | 4,162.00 / 4,145.00 | 4,155.10 | 51.2 | *No Trigger (Consolidating)* |
| **HDFCBANK** | 1,650.00 | +0.60% (Gap Up) | 1,662.00 / 1,648.00 | 1,658.40 | 58.7 | **Strategy 2 BUY** |

### 🚀 Top Market Drivers Identified
* **Gap-and-Go Momentum**: Strong institutional buying in RELIANCE following a +0.85% opening gap that successfully broke above the 1-minute high boundary (₹3,008.50).
* **Multi-Indicator Alignment**: Strategy 2 confirmed HDFCBANK long entry with price closing above the 33 EMA High envelope, trading above VWAP (₹1,658.40), and maintaining an RSI $> 55$.
* **Downside Breakout**: INFY exhibited opening selling pressure, breaching the 1-minute low (₹1,795.00) with an RSI $< 45$.

---

## 2. Draft Narrative & Leadership Summaries

This section displays the generated narrative produced by the **Voice AI Analyst** engine when queried by a trader.

### 🎙️ Scenario Query
> **User Prompt**: *"Summarize gap status, strategy bounds, and key levels for RELIANCE."*

### 🤖 LLM Generated Executive Summary
> **RELIANCE Intraday Technical Overview**
> 
> * **Opening Gap Status**: RELIANCE opened with a **+0.85% Gap Up** relative to yesterday's close (₹2,980.00).
> * **1-Min Breakout Bounds**: The stock cleared its initial 1-minute high (₹3,008.50) at 09:16 AM, confirming bullish opening momentum.
> * **33 EMA Channel Alignment**: Current price action is trading sustained above the upper 33 EMA High envelope on the 3-minute chart.
> * **Volume-Weighted Average Price (VWAP)**: Trading at ₹2,998.20, providing dynamic trailing support.
> * **Actionable Trade Setup**:
>   * **Entry**: ₹3,009.00 (Market/Limit Order)
>   * **Stop Loss**: ₹2,975.00 (Pegged below 1-min opening candle low)
>   * **Target**: ₹3,040.00 (1:1.5 Risk-to-Reward ratio)

---

## 3. Review Mode Output (Flags & Risk Safeguards)

System logs verifying system stability, anti-hallucination guardrails, and alert deduplication.

### 🛡️ System Audit & Boundary Flags
* **Data Completeness Flag**: `DATAFEED_OK` — All required OHLC metrics, volume, and tick inputs were present in the Fyers API v3 payload.
* **LLM Grounding Rule**: Verified zero missing variables. If OHLC payload is incomplete, the LLM enforces refusal output: *"Insufficient candle data to evaluate Strategy 2."*
* **Alert Deduplication Audit**:
  * **09:16:30 AM**: Telegram Alert sent for `RELIANCE BUY @ ₹3,009.00`.
  * **09:17:00 AM**: `st.session_state['alerted_stocks']` flagged duplicate signal $\rightarrow$ **Webhook Skipped** (Prevents alert spam).
* **Execution State Guardrail**: System state locked to `Paper/Scanner Mode`. Live order routing to Fyers broker endpoint remained disabled.