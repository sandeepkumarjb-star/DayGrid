import os
import random
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from fyers_apiv3 import fyersModel

# Load API credentials from .env
load_dotenv()

FYERS_CLIENT_ID = os.getenv("FYERS_CLIENT_ID", "")
FYERS_SECRET_KEY = os.getenv("FYERS_SECRET_KEY", "")
FYERS_REDIRECT_URI = os.getenv("FYERS_REDIRECT_URI", "https://trade.fyers.in/api-product/front/logout.html")


def generate_login_url() -> str:
    """Generate the official Fyers API v3 OAuth authorization URL."""
    if not FYERS_CLIENT_ID or FYERS_CLIENT_ID == "YOUR_FYERS_CLIENT_ID":
        return "#"

    session = fyersModel.SessionModel(
        client_id=FYERS_CLIENT_ID,
        secret_key=FYERS_SECRET_KEY,
        redirect_uri=FYERS_REDIRECT_URI,
        response_type="code",
        grant_type="authorization_code"
    )
    return session.generate_authcode()


def get_fyers_instance(access_token: str):
    """Return an authenticated FyersModel instance."""
    return fyersModel.FyersModel(
        client_id=FYERS_CLIENT_ID,
        is_async=False,
        token=access_token,
        log_path=""
    )


def generate_demo_market_data() -> pd.DataFrame:
    """
    Generate mock intraday data including OH/OL breakout patterns
    for Demo/Fallback mode (Academic Evaluation).
    """
    symbols = [
        "NSE:RELIANCE-EQ", "NSE:TCS-EQ", "NSE:INFY-EQ", "NSE:HDFCBANK-EQ",
        "NSE:ICICIBANK-EQ", "NSE:TATAMOTORS-EQ", "NSE:SBIN-EQ", "NSE:BHARTIARTL-EQ"
    ]

    data = []

    for symbol in symbols:
        prev_close = round(random.uniform(500, 3000), 2)
        pattern_type = random.choice(["OH", "OL", "NORMAL", "NORMAL"])

        if pattern_type == "OH":
            open_price = round(prev_close * random.uniform(0.985, 1.015), 2)
            high_price = open_price  # Open = High
            low_price = round(open_price * random.uniform(0.97, 0.99), 2)
            close_price = round(random.uniform(low_price, open_price), 2)
        elif pattern_type == "OL":
            open_price = round(prev_close * random.uniform(0.985, 1.015), 2)
            low_price = open_price  # Open = Low
            high_price = round(open_price * random.uniform(1.01, 1.03), 2)
            close_price = round(random.uniform(open_price, high_price), 2)
        else:
            open_price = round(prev_close * random.uniform(0.985, 1.015), 2)
            high_price = round(open_price * random.uniform(1.001, 1.02), 2)
            low_price = round(open_price * random.uniform(0.98, 0.999), 2)
            close_price = round(random.uniform(low_price, high_price), 2)

        gap_pct = round(((open_price - prev_close) / prev_close) * 100, 2)

        data.append({
            "symbol": symbol,
            "prev_close": prev_close,
            "open": open_price,
            "high": high_price,
            "low": low_price,
            "close": close_price,
            "gap_pct": gap_pct
        })

    return pd.DataFrame(data)


if __name__ == "__main__":
    print("Testing Demo Data Generation...")
    df = generate_demo_market_data()
    print(df.head())