"""
launch_post.py
--------------
SPECIAL MODULE — First Post / Launch Announcement

This generates a one-time post announcing the AI agent itself.
It describes the approach, architecture, and tech stack — great
for a first post that shows your thinking as a builder.

Called by: main.py --launch
"""

import time
from google import genai
from google.genai import errors as genai_errors
from config import GOOGLE_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GOOGLE_API_KEY)


def _gemini_with_retry(prompt: str, max_retries: int = 4) -> str:
    wait = 10
    for attempt in range(1, max_retries + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt
            )
            return response.text.strip()
        except (genai_errors.ServerError, genai_errors.ClientError):
            if attempt == max_retries:
                raise
            print(f"   ⚠️  Gemini error (attempt {attempt}/{max_retries}). Retrying in {wait}s...")
            time.sleep(wait)
            wait *= 2


# The architecture facts are hardcoded here — no research needed,
# since we're describing our own system
AGENT_ARCHITECTURE = """
AGENT NAME: LinkedIn AI Agent

WHAT IT DOES:
  Automatically researches trending topics, picks the best one,
  generates an image, writes a LinkedIn post, and publishes it —
  all without human input.

PIPELINE (5 steps):
  1. Research   → DuckDuckGo search (free, no API key)
  2. Pick topic → Gemini 2.5 Flash (Google AI Studio free tier)
  3. Image      → Pollinations.ai (100% free, no account needed)
  4. Draft post → Gemini 2.5 Flash (same model, second call)
  5. Publish    → LinkedIn OAuth 2.0 + REST API (ugcPosts endpoint)

TECH STACK:
  - Python 3.13
  - google-genai SDK (Gemini 2.5 Flash)
  - ddgs library (DuckDuckGo search)
  - Pollinations.ai Flux model (image generation)
  - LinkedIn API v2

COST PER RUN: ~$0.00 (all free tier)

BUILT FOR: Learning how to build end-to-end AI agents
"""


def draft_launch_post() -> dict:
    """
    Ask Gemini to write a LinkedIn post announcing the agent.

    Returns a dict with:
      - post_text    : the full LinkedIn post
      - image_prompt : prompt for generating the cover image
    """

    post_prompt = f"""You are a LinkedIn ghostwriter for a data & AI professional.

The person just built an AI agent that automates their LinkedIn posting.
Here are the technical details:

{AGENT_ARCHITECTURE}

Write a LinkedIn post announcing this agent. Follow these rules:
1. Very first line (before anything else): "🧪 TEST POST — This is an automated test and will be deleted. Post + image generated using 100% free-tier AI tools."
2. Blank line after the disclaimer
3. Next line: a punchy hook about building AI agents or automating content (no emoji in hook line)
4. Blank line after hook
5. Explain what the agent does in simple terms (2-3 lines)
6. Share the high-level architecture as a simple numbered flow — keep it readable, not a wall of code
7. Mention the tools used and why they were chosen (especially the free/zero-cost angle)
8. End with a genuine question inviting others to share what they're building
9. Last line: 5 relevant hashtags

Rules:
- Max 280 words
- No hollow openers like "Excited to share" or "Thrilled to announce"
- Write in second person ("you can build...") or impersonal tone — no "I built" statements
- Use 2-3 emojis max, placed naturally

Return ONLY the post text, nothing else.
"""

    image_prompt = (
        "AI pipeline automation diagram, "
        "connected nodes flowing left to right, "
        "search to brain to image to document to publish, "
        "soft blue and orange tones, abstract tech illustration"
    )

    print("✍️  Writing launch post about the agent...")
    post_text = _gemini_with_retry(post_prompt)
    print("✅ Launch post drafted")

    return {
        "post_text":    post_text,
        "image_prompt": image_prompt,
    }


# ── Quick test ─────────────────────────────────────────────────
if __name__ == "__main__":
    result = draft_launch_post()
    print("\n" + "="*60)
    print("📄 LAUNCH POST DRAFT:")
    print("="*60)
    print(result["post_text"])
    print("="*60)
    print(f"\n🖼️  Image prompt: {result['image_prompt']}")
