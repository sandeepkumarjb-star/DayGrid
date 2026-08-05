import pandas as pd


def filter_oh_ol_candidates(
    df: pd.DataFrame, max_gap_pct: float = 2.0
) -> dict:
    """Filter stocks based on Open=High and Open=Low breakout strategy with gap percentage limits.

    :param df: DataFrame containing market data (symbol, open, high, low, close,
        gap_pct)
    :param max_gap_pct: Maximum allowed gap percentage (default: 2.0%)
    :return: Dictionary containing DataFrames for 'open_low' (bullish) and
        'open_high' (bearish)
    """
    if df.empty:
        return {"open_low": pd.DataFrame(), "open_high": pd.DataFrame()}

    # Apply Gap Filter (< max_gap_pct in absolute terms)
    valid_gap_df = df[df["gap_pct"].abs() <= max_gap_pct].copy()

    # Open = Low (Bullish Breakout Potential)
    # Using small threshold for precision floating point comparison
    ol_candidates = valid_gap_df[
        (valid_gap_df["open"] - valid_gap_df["low"]).abs() < 0.05
    ].copy()
    ol_candidates["signal"] = "BUY (Open=Low)"

    # Open = High (Bearish Breakout Potential)
    oh_candidates = valid_gap_df[
        (valid_gap_df["open"] - valid_gap_df["high"]).abs() < 0.05
    ].copy()
    oh_candidates["signal"] = "SELL (Open=High)"

    return {"open_low": ol_candidates, "open_high": oh_candidates}


if __name__ == "__main__":
    from fyers_auth import generate_demo_market_data

    # Quick test using demo data generator
    raw_data = generate_demo_market_data()
    signals = filter_oh_ol_candidates(raw_data)

    print("=== OPEN = LOW (BULLISH) ===")
    print(signals["open_low"][["symbol", "open", "low", "gap_pct", "signal"]])

    print("\n=== OPEN = HIGH (BEARISH) ===")
    print(signals["open_high"][["symbol", "open", "high", "gap_pct", "signal"]])