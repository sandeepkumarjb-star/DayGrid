import os
import re
import tempfile
import pandas as pd
from dotenv import load_dotenv
from groq import Groq
from gtts import gTTS

load_dotenv()


def fetch_stock_day_summary(fyers_instance, symbol: str):
    """
    Fetches intraday data for a given symbol and computes summary metrics
    for Strategy 1 and Strategy 2 safely without timestamp index errors.
    """
    try:
        from fyers_handler import fetch_symbol_1m_data

        df_1m, prev_close, err = fetch_symbol_1m_data(fyers_instance, symbol)
        if err or df_1m is None or df_1m.empty:
            return None, f"Failed to fetch data for {symbol}: {err}"

        # Strategy 1 Metrics (1-Min Opening Candle)
        first_candle = df_1m.iloc[0]
        open_price = float(first_candle['open'])
        c1_type = "BULLISH 🟢" if float(first_candle['close']) >= open_price else "BEARISH 🔴"
        gap_pct = ((open_price - prev_close) / prev_close) * 100

        # Create a copy and ensure timestamp is a DatetimeIndex for safe resampling
        df_work = df_1m.copy()
        if 'timestamp' in df_work.columns:
            df_work['timestamp'] = pd.to_datetime(df_work['timestamp'])
            df_work.set_index('timestamp', inplace=True)
        elif not isinstance(df_work.index, pd.DatetimeIndex):
            df_work.index = pd.to_datetime(df_work.index)

        # Strategy 2 Metrics (3-Min Resampled Data)
        df_3m = df_work.resample('3min').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna().reset_index()

        if len(df_3m) >= 33:
            # Inline EMA, VWAP, RSI calculation
            df_3m['ema_33_high'] = df_3m['high'].ewm(span=33, adjust=False).mean()
            df_3m['ema_33_low'] = df_3m['low'].ewm(span=33, adjust=False).mean()

            # VWAP Calculation
            typical_price = (df_3m['high'] + df_3m['low'] + df_3m['close']) / 3
            df_3m['vwap'] = (typical_price * df_3m['volume']).cumsum() / df_3m['volume'].cumsum()

            # RSI Calculation (33 Period)
            delta = df_3m['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=33).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=33).mean()
            rs = gain / loss
            df_3m['rsi_33'] = 100 - (100 / (1 + rs))

            latest_3m = df_3m.iloc[-1]
            strat2_data = {
                "status": "Calculated",
                "latest_close": float(latest_3m['close']),
                "ema_33_high": float(latest_3m['ema_33_high']),
                "ema_33_low": float(latest_3m['ema_33_low']),
                "vwap": float(latest_3m['vwap']),
                "rsi_33": float(latest_3m['rsi_33']) if pd.notna(latest_3m['rsi_33']) else 50.0
            }
        else:
            strat2_data = {"status": f"Insufficient 3-min candles ({len(df_3m)}/33)"}

        summary = {
            "symbol": symbol,
            "open_price": open_price,
            "prev_close": prev_close,
            "gap_pct": gap_pct,
            "candle_1m": {"type": c1_type, "high": float(first_candle['high']), "low": float(first_candle['low'])},
            "strat2": strat2_data
        }
        return summary, None

    except Exception as e:
        return None, f"Error summarizing stock data: {str(e)}"


def analyze_stock_with_ai(summary_data: dict, user_query: str) -> str:
    """
    Queries Groq Llama3 model for dynamic intraday analysis.
    Always includes key levels/metrics while explicitly addressing custom user queries.
    Restricts output length to 10-15 lines max.
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        return "⚠️ Error: GROQ_API_KEY is not set in your .env file."

    try:
        client = Groq(api_key=groq_api_key)

        prompt = f"""
You are a expert NSE intraday momentum analyst. 

Stock Summary Data:
- Symbol: {summary_data['symbol']}
- Open: ₹{summary_data['open_price']:.2f} | Prev Close: ₹{summary_data['prev_close']:.2f} (Gap: {summary_data['gap_pct']:+.2f}%)
- Strat 1 (1-Min Opening Candle): High ₹{summary_data['candle_1m']['high']:.2f} | Low ₹{summary_data['candle_1m']['low']:.2f} | Bias: {summary_data['candle_1m']['type']}
- Strat 2 (3-Min Indicators): {summary_data['strat2']}

User Query: "{user_query}"

Instructions:
1. Always begin with a crisp 4-bullet point summary of current setup:
   - **Price & Gap Status:** Gap Up/Down/Flat (% change).
   - **Strat 1 Bounds:** Opening 1-min High/Low range.
   - **Strat 2 Alignment:** Price vs 33 EMA Channel & VWAP position.
   - **Key Levels & Trigger:** Immediate Support/Resistance and actionable trade trigger.
2. If the user asked a specific question in "User Query" that goes beyond the default 4 points, append a concise direct response right below the bullets.
3. STRICT CONSTRAINT: Keep the ENTIRE response to maximum 10 to 15 lines. Be clear, direct, and actionable.
"""

        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=400
        )
        return completion.choices[0].message.content

    except Exception as e:
        return f"⚠️ Error generating AI analysis: {str(e)}"


def transcribe_audio_with_whisper(audio_file_buffer) -> str:
    """
    Transcribes spoken voice audio buffer to text using Groq Whisper API.
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        return "GROQ_API_KEY missing"

    try:
        client = Groq(api_key=groq_api_key)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_audio:
            temp_audio.write(audio_file_buffer.read())
            temp_audio_path = temp_audio.name

        with open(temp_audio_path, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=(temp_audio_path, file.read()),
                model="whisper-large-v3-turbo",
                response_format="json",
                language="en"
            )

        os.remove(temp_audio_path)
        return transcription.text

    except Exception as e:
        return f"Audio transcription error: {str(e)}"


def generate_audio_speech(text_content: str) -> str:
    """
    Converts AI response text into an MP3 audio file using Google Text-to-Speech (gTTS).
    Sanitizes markdown and trims input length (~500 chars max) for concise voice readout.
    """
    try:
        if not text_content or not text_content.strip():
            return None

        clean_text = re.sub(r'[\*#_`~>\-\+\|]', ' ', text_content)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()

        if len(clean_text) > 500:
            clean_text = clean_text[:500] + "... Check chart for exact triggers."

        tts = gTTS(text=clean_text, lang='en', tld='co.in', slow=False)

        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tts.save(temp_file.name)
        return temp_file.name

    except Exception as e:
        print(f"gTTS Audio Generation Error: {e}")
        return None