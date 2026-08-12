import datetime
import pandas as pd


def fetch_symbol_1m_data(fyers_instance, symbol: str):
    """
    Fetches 1-minute historical candle data for up to 10 days
    to handle weekends and trading holidays cleanly.
    """
    clean_sym = symbol.strip().upper()
    if clean_sym.startswith("NSE:") and clean_sym.endswith("-EQ"):
        formatted_symbol = clean_sym
    elif clean_sym.startswith("NSE:"):
        formatted_symbol = f"{clean_sym}-EQ"
    else:
        formatted_symbol = f"NSE:{clean_sym}-EQ"

    today = datetime.date.today()
    # 10 days lookback guarantees capturing active market days across weekends
    from_date = (today - datetime.timedelta(days=10)).strftime("%Y-%m-%d")
    to_date = today.strftime("%Y-%m-%d")

    data_request = {
        "symbol": formatted_symbol,
        "resolution": "1",
        "date_format": "1",
        "range_from": from_date,
        "range_to": to_date,
        "cont_flag": "1"
    }

    try:
        response = fyers_instance.history(data=data_request)
        if not isinstance(response, dict) or response.get("s") != "ok" or not response.get("candles"):
            return None, None, f"No candle data returned for '{formatted_symbol}'. Check if today's access token is fresh or market is open."

        candles = response["candles"]
        df_1m = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df_1m["datetime"] = pd.to_datetime(df_1m["timestamp"], unit="s").dt.tz_localize("UTC").dt.tz_convert("Asia/Kolkata")
        df_1m["date"] = df_1m["datetime"].dt.date

        unique_dates = sorted(df_1m["date"].unique())
        if not unique_dates:
            return None, None, f"No trading candles found in date range for '{formatted_symbol}'"

        latest_date = unique_dates[-1]
        df_today_1m = df_1m[df_1m["date"] == latest_date].sort_values("datetime").reset_index(drop=True)

        if len(unique_dates) >= 2:
            prev_date = unique_dates[-2]
            df_prev = df_1m[df_1m["date"] == prev_date].sort_values("datetime")
            prev_close = float(df_prev.iloc[-1]["close"])
        else:
            prev_close = float(df_today_1m.iloc[0]["open"])

        return df_today_1m, prev_close, None

    except Exception as e:
        return None, None, f"Error fetching Fyers data: {str(e)}"