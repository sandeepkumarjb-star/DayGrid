import os
import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


def send_telegram_alert(message: str) -> bool:
    """Send an alert message via Telegram Bot API."""
    if (
        not TELEGRAM_BOT_TOKEN
        or TELEGRAM_BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN"
    ):
        print("[Telegram Alert Skipped]: Token not configured.")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
    }

    try:
        response = requests.post(url, json=payload, timeout=5)
        if response.status_code == 200:
            print("[Telegram Alert]: Sent successfully!")
            return True
        else:
            print(f"[Telegram Alert Failed]: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"[Telegram Alert Error]: {e}")
        return False


def format_signal_message(row: dict) -> str:
    """Format a single signal into a clean markdown message for Telegram."""
    direction_emoji = "🟢 BUY" if "BUY" in row.get("signal", "") else "🔴 SELL"
    message = (
        f"🚨 *DayGrid Strategy Alert* 🚨\n\n"
        f"*Symbol:* `{row['symbol']}`\n"
        f"*Signal:* {direction_emoji}\n"
        f"*Open:* {row['open']}\n"
        f"*High:* {row['high']}\n"
        f"*Low:* {row['low']}\n"
        f"*Gap:* {row['gap_pct']}%\n"
    )
    return message


if __name__ == "__main__":
    # Test message formatter
    sample_signal = {
        "symbol": "NSE:RELIANCE-EQ",
        "signal": "BUY (Open=Low)",
        "open": 2500.0,
        "high": 2540.0,
        "low": 2500.0,
        "gap_pct": 0.5,
    }
    print("Sample Formatted Telegram Message:\n")
    print(format_signal_message(sample_signal))
    send_telegram_alert(format_signal_message(sample_signal))