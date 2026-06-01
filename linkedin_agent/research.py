"""
research.py
-----------
MODULE 1 — Research

What it does:
  Uses DuckDuckGo (free, no API key needed) to search for recent news
  and discussions in your chosen niche. Returns a list of candidate
  topics with their title, snippet, and source URL.

Why DuckDuckGo?
  - No API key or account needed
  - The `duckduckgo-search` Python library is free
  - Good enough for finding trending articles

How to test this module alone:
  python research.py
"""

from ddgs import DDGS
from config import POST_NICHE, RESEARCH_DEPTH


def fetch_trending_topics(niche: str = POST_NICHE, count: int = RESEARCH_DEPTH) -> list[dict]:
    """
    Search DuckDuckGo for recent articles/discussions in `niche`.

    Returns a list of dicts, each with:
      - title   : headline of the article
      - snippet : short description
      - url     : source link
    """
    # We add "latest trends 2025" to bias results toward recent content
    query = f"{niche} latest trends insights 2025"
    print(f"🔍 Searching: '{query}'")

    results = []

    # DDGS() is the DuckDuckGo Search client
    # max_results controls how many articles we fetch
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=count):
            results.append({
                "title":   r.get("title", ""),
                "snippet": r.get("body", ""),
                "url":     r.get("href", ""),
            })

    print(f"✅ Found {len(results)} topics")
    return results


# ── Quick test ─────────────────────────────────────────────────
if __name__ == "__main__":
    topics = fetch_trending_topics()
    print("\n📋 Candidate Topics:")
    for i, t in enumerate(topics, 1):
        print(f"\n  {i}. {t['title']}")
        print(f"     {t['snippet'][:120]}...")
        print(f"     🔗 {t['url']}")
