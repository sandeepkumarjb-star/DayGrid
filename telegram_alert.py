import os
import requests
import streamlit.components.v1 as components


def send_telegram_alert(symbol: str, strategy: str, signal: str, entry_price: str, stop_loss: str, reason: str):
    """Sends an instant formatted alert message to your Telegram channel/chat."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        return

    emoji = "🚀" if "BUY" in signal else "🔻"

    message = (
        f"{emoji} <b>BREAKOUT ALERT DETECTED!</b>\n\n"
        f"<b>Symbol:</b> {symbol}\n"
        f"<b>Strategy:</b> {strategy}\n"
        f"<b>Signal:</b> {signal}\n"
        f"<b>Entry Price:</b> {entry_price}\n"
        f"<b>Stop Loss:</b> {stop_loss}\n\n"
        f"💡 <i>{reason}</i>"
    )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }

    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Failed to send Telegram alert: {e}")


def play_alert_sound():
    """Plays an audio chime directly in the browser via HTML5 Audio."""
    sound_html = """
        <audio autoplay style="display:none;">
            <source src="https://assets.mixkit.co/active_storage/sfx/2869/2869-preview.mp3" type="audio/mpeg">
        </audio>
    """
    components.html(sound_html, height=0, width=0)