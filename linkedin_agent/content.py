"""
content.py
----------
MODULE 2 — Content Intelligence

What it does:
  Takes the list of raw research topics and asks Gemini to:
    1. Pick the single most LinkedIn-worthy topic
    2. Summarize it clearly and concisely
    3. Add a human angle (why it matters to real people)

Why Gemini 1.5 Flash?
  - FREE tier: 1500 requests/day, no billing needed
  - Fast (~1-2 seconds per call)
  - Get your API key at: https://aistudio.google.com/apikey

How to test this module alone:
  python content.py
"""

import json
import time
from google import genai
from google.genai import errors as genai_errors
from config import GOOGLE_API_KEY, GEMINI_MODEL, POST_NICHE


# Instantiate the Google AI client (done once at module load)
client = genai.Client(api_key=GOOGLE_API_KEY)


def _gemini_with_retry(prompt: str, max_retries: int = 4) -> str:
    """Call Gemini with exponential backoff — handles 503 and 429 gracefully."""
    wait = 10
    for attempt in range(1, max_retries + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt
            )
            return response.text.strip()
        except (genai_errors.ServerError, genai_errors.ClientError) as e:
            if attempt == max_retries:
                raise
            print(f"   ⚠️  Gemini error (attempt {attempt}/{max_retries}). "
                  f"Retrying in {wait}s...")
            time.sleep(wait)
            wait *= 2


def pick_and_summarize(topics: list[dict], niche: str = POST_NICHE) -> dict:
    """
    Ask Claude to pick the best topic from the list and summarize it.

    Input:  list of {"title", "snippet", "url"} dicts
    Output: dict with keys:
              - chosen_title   : the selected topic headline
              - summary        : 3-4 sentence plain-English summary
              - human_angle    : why this matters to professionals
              - image_prompt   : a prompt we'll use for image generation
              - source_url     : original article link
    """

    # Format the topics list into readable text for the prompt
    topics_text = "\n".join(
        f"{i+1}. {t['title']}\n   {t['snippet'][:200]}"
        for i, t in enumerate(topics)
    )

    prompt = f"""You are a LinkedIn content strategist helping professionals in the {niche} space.

Here are {len(topics)} recent articles/topics I found online:

{topics_text}

Your tasks:
1. Pick the ONE topic most likely to get engagement on LinkedIn (consider: relevance, timeliness, broad professional appeal)
2. Write a 3-4 sentence summary in plain, jargon-free English
3. Add a "human angle" — 1-2 sentences on why this matters to a working professional
4. Write a short image generation prompt (under 20 words) for a clean, professional LinkedIn graphic

Respond ONLY with valid JSON in this exact format:
{{
  "chosen_index": <number from 1 to {len(topics)}>,
  "chosen_title": "<headline>",
  "summary": "<3-4 sentence summary>",
  "human_angle": "<1-2 sentences on why it matters>",
  "image_prompt": "<short prompt for image generation>"
}}"""

    print("🤖 Asking Gemini to pick and summarize the best topic...")

    raw_text = _gemini_with_retry(prompt)

    # Sometimes Claude adds markdown fences (```json ... ```) — strip them
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]

    result = json.loads(raw_text)

    # Attach the source URL from the original topics list
    idx = result.get("chosen_index", 1) - 1  # convert 1-based to 0-based
    result["source_url"] = topics[idx]["url"] if idx < len(topics) else ""

    print(f"✅ Picked: {result['chosen_title']}")
    return result


# ── Quick test ─────────────────────────────────────────────────
if __name__ == "__main__":
    # Simulate what research.py would return
    mock_topics = [
        {
            "title": "How Agentic AI Is Reshaping Enterprise Workflows",
            "snippet": "Companies are deploying autonomous AI agents that can browse, decide, and act — changing how teams operate.",
            "url": "https://example.com/agentic-ai"
        },
        {
            "title": "The Rise of Small Language Models in Edge Devices",
            "snippet": "Smaller, efficient LLMs are being deployed directly on devices without cloud connectivity, unlocking new use cases.",
            "url": "https://example.com/small-llms"
        },
        {
            "title": "Data Mesh vs Data Fabric: Which Architecture Wins in 2025?",
            "snippet": "Enterprises are debating two competing data architecture philosophies as data volumes explode.",
            "url": "https://example.com/data-mesh"
        },
    ]

    result = pick_and_summarize(mock_topics)
    print("\n📝 Content Result:")
    for k, v in result.items():
        print(f"  {k}: {v}")
