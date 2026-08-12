import os
import webbrowser
from dotenv import load_dotenv, set_key
from fyers_apiv3 import fyersModel

# Load environment variables from .env
dotenv_path = ".env"
load_dotenv(dotenv_path)

client_id = os.getenv("FYERS_CLIENT_ID")
secret_key = os.getenv("FYERS_SECRET_KEY")
redirect_uri = os.getenv("FYERS_REDIRECT_URI")

if not client_id or not secret_key or not redirect_uri:
    print("❌ Missing credentials in .env file! Please check FYERS_CLIENT_ID, FYERS_SECRET_KEY, and FYERS_REDIRECT_URI.")
    exit()

# Initialize session
session = fyersModel.SessionModel(
    client_id=client_id,
    secret_key=secret_key,
    redirect_uri=redirect_uri,
    response_type="code",
    grant_type="authorization_code"
)

# Step 1: Generate Login URL
login_url = session.generate_authcode()
print("\n🔗 Opening browser for Fyers Login...")
print(f"URL: {login_url}\n")

# Automatically open browser
webbrowser.open(login_url)

# Step 2: Get Auth Code from redirected URL
auth_code = input("👉 Enter the 'auth_code' from the redirected URL: ").strip()

if not auth_code:
    print("❌ Auth code cannot be empty.")
    exit()

# Step 3: Generate Token
session.set_token(auth_code)
response = session.generate_token()

if isinstance(response, dict) and response.get("s") == "ok":
    access_token = response.get("access_token")
    print("\n✅ Authentication Successful!")

    # Save directly to .env
    set_key(dotenv_path, "FYERS_ACCESS_TOKEN", access_token)
    print("💾 Saved new FYERS_ACCESS_TOKEN to .env automatically!")
else:
    print(f"\n❌ Failed to generate token: {response}")