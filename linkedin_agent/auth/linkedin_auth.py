"""
auth/linkedin_auth.py
----------------------
ONE-TIME SETUP — LinkedIn OAuth 2.0

Run this script ONCE to get your LinkedIn access token.
It will:
  1. Open your browser to LinkedIn's login page
  2. After you approve, LinkedIn redirects to localhost with a `code`
  3. We exchange that code for an access token
  4. Save the token to your .env file automatically

You only need to re-run this if your token expires (they last 60 days).

HOW TO RUN:
  python auth/linkedin_auth.py

PREREQUISITES:
  - A LinkedIn Developer App (see README or instructions below)
  - LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET in your .env
  - Redirect URI set to: http://localhost:8080/callback  ← add this in your app settings

LinkedIn App Setup (do this first, takes ~5 minutes):
  1. Go to https://developer.linkedin.com/
  2. Click "Create App"
  3. Fill in: App name, LinkedIn Page (your profile page URL), App logo
  4. Under "Products", request access to "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect"
  5. Under "Auth" tab → Redirect URLs → add: http://localhost:8080/callback
  6. Copy your Client ID and Client Secret into .env
"""

import os
import sys
import urllib.parse
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

import requests
from dotenv import load_dotenv, set_key

# Add parent directory so we can import config
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import LINKEDIN_CLIENT_ID, LINKEDIN_CLIENT_SECRET

load_dotenv()

REDIRECT_URI = "http://localhost:8080/callback"
SCOPE = "openid profile email w_member_social"
ENV_FILE = Path(__file__).parent.parent / ".env"

# This global variable captures the auth code from LinkedIn's redirect
_auth_code = None


class CallbackHandler(BaseHTTPRequestHandler):
    """
    A tiny one-request HTTP server that listens for LinkedIn's redirect.
    When LinkedIn sends the user back to localhost:8080/callback?code=XXX,
    this handler captures the `code` query parameter.
    """

    def do_GET(self):
        global _auth_code
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if "code" in params:
            _auth_code = params["code"][0]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<h2>Auth successful! You can close this tab.</h2>")
            print("✅ Got auth code from LinkedIn")
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"<h2>Error: no code received.</h2>")

    def log_message(self, *args):
        pass  # Suppress default HTTP server logs


def get_access_token():
    """Full OAuth 2.0 flow: browser login → code → token → save to .env"""

    # Step 1: Build the authorization URL
    auth_url = (
        "https://www.linkedin.com/oauth/v2/authorization"
        f"?response_type=code"
        f"&client_id={LINKEDIN_CLIENT_ID}"
        f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
        f"&scope={urllib.parse.quote(SCOPE)}"
    )

    print("\n🌐 Opening LinkedIn in your browser...")
    print("   Please log in and click 'Allow'")
    webbrowser.open(auth_url)

    # Step 2: Start local server to catch the redirect
    print("⏳ Waiting for LinkedIn to redirect back (localhost:8080)...")
    server = HTTPServer(("localhost", 8080), CallbackHandler)
    server.handle_request()  # Handle exactly ONE request, then stop

    if not _auth_code:
        raise RuntimeError("Did not receive auth code. Did you approve the app?")

    # Step 3: Exchange the code for an access token
    print("🔄 Exchanging code for access token...")
    token_response = requests.post(
        "https://www.linkedin.com/oauth/v2/accessToken",
        data={
            "grant_type":    "authorization_code",
            "code":          _auth_code,
            "redirect_uri":  REDIRECT_URI,
            "client_id":     LINKEDIN_CLIENT_ID,
            "client_secret": LINKEDIN_CLIENT_SECRET,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token_response.raise_for_status()
    token_data = token_response.json()

    access_token = token_data["access_token"]
    expires_in   = token_data.get("expires_in", "unknown")

    # Step 4: Save token to .env automatically
    env_path = str(ENV_FILE)
    if not ENV_FILE.exists():
        ENV_FILE.write_text("")  # Create .env if it doesn't exist yet

    set_key(env_path, "LINKEDIN_ACCESS_TOKEN", access_token)
    print(f"\n✅ Access token saved to .env")
    print(f"   Token expires in: {int(expires_in)//86400} days")
    print(f"\nYou're all set! Run python main.py to post.")

    return access_token


if __name__ == "__main__":
    get_access_token()
