"""
test_gemini.py
--------------
Quick diagnostic — run this to check your API key and available models.

Run with:
  python test_gemini.py
"""

from google import genai
from config import GOOGLE_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GOOGLE_API_KEY)

# ── Test 1: List all models your key can access ────────────────
print("📋 Models available on your API key:\n")
for m in client.models.list():
    # Only show generative models (skip embedding models etc.)
    if "generateContent" in (m.supported_actions or []):
        print(f"  ✅ {m.name}")

# ── Test 2: Try a minimal call with current model ──────────────
print(f"\n🧪 Testing a minimal call with '{GEMINI_MODEL}'...")
try:
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Say hello in one word."
    )
    print(f"  ✅ Works! Response: {response.text.strip()}")
except Exception as e:
    print(f"  ❌ Failed: {e}")
