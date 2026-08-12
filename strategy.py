import pandas as pd
import numpy as np


def calculate_rsi(series: pd.Series, period: int = 33) -> pd.Series:
    """Calculates Relative Strength Index (RSI)."""
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)


def calculate_vwap(df: pd.DataFrame) -> pd.Series:
    """Calculates Intraday Volume Weighted Average Price (VWAP)."""
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    tp_vol = typical_price * df["volume"]
    cum_tp_vol = tp_vol.groupby(df["date"]).cumsum()
    cum_vol = df["volume"].groupby(df["date"]).cumsum()
    vwap = cum_tp_vol / cum_vol.replace(0, np.nan)
    return vwap.fillna(df["close"])


def evaluate_strategy_1_gap_breakout(df_1m: pd.DataFrame, prev_close: float) -> dict:
    """Evaluates Strategy 1 (1-Min Open Gap Breakout)."""
    if df_1m is None or df_1m.empty or len(df_1m) < 2:
        return {"signal": "NO_SIGNAL", "reason": "Insufficient 1-min candle data"}

    first_candle = df_1m.iloc[0]
    first_open = float(first_candle["open"])
    first_high = float(first_candle["high"])
    first_low = float(first_candle["low"])

    gap_pct = ((first_open - prev_close) / prev_close) * 100 if prev_close else 0.0

    latest_candle = df_1m.iloc[-1]
    latest_close = float(latest_candle["close"])

    if gap_pct > 0 and latest_close > first_high:
        return {
            "signal": "BUY",
            "entry_price": latest_close,
            "stop_loss": first_low,
            "gap_pct": gap_pct,
            "reason": f"Gapped Up ({gap_pct:+.2f}%) & broke 1-min High ₹{first_high:.2f}"
        }
    elif gap_pct < 0 and latest_close < first_low:
        return {
            "signal": "SELL",
            "entry_price": latest_close,
            "stop_loss": first_high,
            "gap_pct": gap_pct,
            "reason": f"Gapped Down ({gap_pct:+.2f}%) & broke 1-min Low ₹{first_low:.2f}"
        }

    return {"signal": "NO_SIGNAL", "reason": "Inside opening range / No breakout"}


def evaluate_strategy_2_33ema_channel(df_1m: pd.DataFrame) -> dict:
    """
    Evaluates Strategy 2 (3-Min 33 EMA High/Low + VWAP + RSI 33).
    Dynamically resamples 1-min candles into 3-min bars.
    """
    if df_1m is None or df_1m.empty or len(df_1m) < 33:
        return {"signal": "NO_SIGNAL", "reason": "Need at least 33 candles for 33 EMA calculation"}

    df_1m_indexed = df_1m.copy()
    if "datetime" in df_1m_indexed.columns:
        df_1m_indexed = df_1m_indexed.set_index("datetime")

    df_3m = df_1m_indexed.groupby("date").resample("3min").agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum"
    }).dropna().reset_index()

    if len(df_3m) < 33:
        return {"signal": "NO_SIGNAL", "reason": f"Insufficient 3-min candles ({len(df_3m)}/33 bars)"}

    # Calculate Indicators on 3-Min Data
    df_3m["ema_33_high"] = df_3m["high"].ewm(span=33, adjust=False).mean()
    df_3m["ema_33_low"] = df_3m["low"].ewm(span=33, adjust=False).mean()
    df_3m["rsi_33"] = calculate_rsi(df_3m["close"], period=33)
    df_3m["vwap"] = calculate_vwap(df_3m)

    latest_3m = df_3m.iloc[-1]
    c_price = float(latest_3m["close"])
    e_high = float(latest_3m["ema_33_high"])
    e_low = float(latest_3m["ema_33_low"])
    vwap_val = float(latest_3m["vwap"])
    rsi_val = float(latest_3m["rsi_33"])

    is_long = (c_price > e_high) and (c_price > vwap_val) and (rsi_val > 55)
    is_short = (c_price < e_low) and (c_price < vwap_val) and (rsi_val < 45)

    if is_long:
        return {
            "signal": "BUY",
            "entry_price": c_price,
            "stop_loss": e_low,
            "ema_high": e_high,
            "vwap": vwap_val,
            "rsi": rsi_val,
            "reason": f"Close (₹{c_price:.2f}) > 33 EMA High (₹{e_high:.2f}), > VWAP (₹{vwap_val:.2f}), RSI={rsi_val:.1f} (>55)"
        }
    elif is_short:
        return {
            "signal": "SELL",
            "entry_price": c_price,
            "stop_loss": e_high,
            "ema_low": e_low,
            "vwap": vwap_val,
            "rsi": rsi_val,
            "reason": f"Close (₹{c_price:.2f}) < 33 EMA Low (₹{e_low:.2f}), < VWAP (₹{vwap_val:.2f}), RSI={rsi_val:.1f} (<45)"
        }

    return {
        "signal": "NO_SIGNAL",
        "reason": f"No setup (Close: ₹{c_price:.2f}, 33 EMA High: ₹{e_high:.2f}, VWAP: ₹{vwap_val:.2f}, RSI: {rsi_val:.1f})"
    }