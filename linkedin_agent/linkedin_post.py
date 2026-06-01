"""
linkedin_post.py
----------------
MODULE 4 — LinkedIn Post Drafter + Poster

What it does (two responsibilities):
  A) draft_post()  — asks Gemini to write a LinkedIn post from the content summary
  B) post_to_linkedin() — uploads image + posts text to LinkedIn via REST API

LinkedIn API used:
  - POST /v2/assets?action=registerUpload  → get an upload URL for the image
  - PUT  <upload_url>                      → upload the actual image bytes
  - POST /v2/ugcPosts                      → create the post with text + image

Note on API access:
  The `w_member_social` scope (required for posting) needs to be approved
  by LinkedIn. After creating your app, request the "Share on LinkedIn" product.
  Some accounts get instant access; others take a few days.

How to test ONLY the drafter (no LinkedIn needed):
  python linkedin_post.py
"""

import time
import requests
from pathlib import Path
from config import GOOGLE_API_KEY, GEMINI_MODEL, LINKEDIN_ACCESS_TOKEN
from google import genai
from google.genai import errors as genai_errors

client = genai.Client(api_key=GOOGLE_API_KEY)


def _gemini_with_retry(prompt: str, max_retries: int = 4) -> str:
    """
    Call Gemini with exponential backoff retry.

    Why we need this:
      Gemini's free tier has low rate limits (5 RPM) and occasionally returns
      503 (server overloaded) or 429 (rate limited). Rather than crashing,
      we wait and retry automatically.

    Exponential backoff means we wait longer each attempt:
      Attempt 1 fails → wait 10s
      Attempt 2 fails → wait 20s
      Attempt 3 fails → wait 40s
      Attempt 4 fails → give up and raise the error
    """
    wait = 10  # seconds before first retry
    for attempt in range(1, max_retries + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt
            )
            return response.text.strip()
        except (genai_errors.ServerError, genai_errors.ClientError) as e:
            if attempt == max_retries:
                raise  # out of retries — let it bubble up
            print(f"   ⚠️  Gemini returned an error (attempt {attempt}/{max_retries}). "
                  f"Retrying in {wait}s...")
            time.sleep(wait)
            wait *= 2  # double the wait time each attempt


# ── Part A: Draft the post ─────────────────────────────────────

def draft_post(content: dict) -> str:
    """
    Ask Claude to write a LinkedIn post from the summarized content.

    Input:  content dict from content.py (chosen_title, summary, human_angle, source_url)
    Output: the full post text as a string (ready to publish)

    LinkedIn post best practices baked into the prompt:
      - Hook in the first line (gets people to click "see more")
      - Short paragraphs (easier to read on mobile)
      - 3-5 relevant hashtags at the end
      - Ends with a question to drive comments
      - 150-300 words total
    """

    prompt = f"""You are a LinkedIn ghostwriter for a data & AI professional.

Topic: {content['chosen_title']}
Summary: {content['summary']}
Why it matters: {content['human_angle']}

Write a LinkedIn post following these rules:
1. Very first line (before anything else): "🧪 TEST POST — This is an automated test and will be deleted. Post + image generated using 100% free-tier AI tools."
2. Blank line after the disclaimer
3. Next line is a bold hook (no emoji in the hook line, just a strong statement or question)
4. Blank line after the hook
5. 3-4 short paragraphs (2-3 lines each), each separated by a blank line
6. Use 1-2 emojis max in the body
7. End with a genuine question to spark conversation
8. Last line: 4-5 relevant hashtags

Do NOT include: "I", "we", "our company", or any first-person references.
Do NOT use "Exciting!" or "Thrilled!" or similar hollow openers.
Do NOT add a "Sources:" section.

Return ONLY the post text. No preamble, no quotes around it.
"""

    print("✍️  Drafting LinkedIn post...")

    post_text = _gemini_with_retry(prompt)
    print("✅ Post drafted")
    return post_text


# ── Part B: Upload image + create post ────────────────────────

def _get_person_urn(access_token: str) -> str:
    """Get the LinkedIn member URN (like 'urn:li:person:ABC123') for the authed user."""
    resp = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    resp.raise_for_status()
    sub = resp.json().get("sub")  # OpenID Connect subject = LinkedIn member ID
    return f"urn:li:person:{sub}"


def _upload_image(image_path: Path, access_token: str, person_urn: str) -> str:
    """
    Upload an image to LinkedIn's media servers.
    Returns the asset URN needed to attach it to a post.

    LinkedIn image upload is a 2-step process:
      Step 1: Register the upload (LinkedIn gives us a URL to PUT the image to)
      Step 2: PUT the actual image bytes to that URL
    """
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    # Step 1: Register the upload
    register_payload = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": person_urn,
            "serviceRelationships": [{
                "relationshipType": "OWNER",
                "identifier": "urn:li:userGeneratedContent"
            }]
        }
    }

    print("📤 Registering image upload with LinkedIn...")
    reg_resp = requests.post(
        "https://api.linkedin.com/v2/assets?action=registerUpload",
        headers=headers,
        json=register_payload
    )
    reg_resp.raise_for_status()
    reg_data = reg_resp.json()

    asset_urn   = reg_data["value"]["asset"]
    upload_url  = reg_data["value"]["uploadMechanism"][
        "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"
    ]["uploadUrl"]

    # Step 2: PUT the image bytes
    print("📤 Uploading image bytes...")
    with open(image_path, "rb") as f:
        upload_resp = requests.put(
            upload_url,
            data=f,
            headers={"Authorization": f"Bearer {access_token}"}
        )
    upload_resp.raise_for_status()

    print(f"✅ Image uploaded → {asset_urn}")
    return asset_urn


def post_to_linkedin(post_text: str, image_path: Path) -> dict:
    """
    Publish text + image to LinkedIn as a UGC (User Generated Content) post.
    Returns the LinkedIn API response dict.
    """
    if not LINKEDIN_ACCESS_TOKEN:
        raise EnvironmentError(
            "LINKEDIN_ACCESS_TOKEN is not set.\n"
            "Run: python auth/linkedin_auth.py first."
        )

    token = LINKEDIN_ACCESS_TOKEN

    # Get the authenticated user's URN
    person_urn = _get_person_urn(token)
    print(f"👤 Posting as: {person_urn}")

    # Upload the image and get its asset URN
    asset_urn = _upload_image(image_path, token, person_urn)

    # Build the UGC post payload
    post_payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": post_text},
                "shareMediaCategory": "IMAGE",
                "media": [{
                    "status": "READY",
                    "description": {"text": ""},
                    "media": asset_urn,
                    "title": {"text": ""},
                }]
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    print("🚀 Publishing post to LinkedIn...")
    resp = requests.post(
        "https://api.linkedin.com/v2/ugcPosts",
        headers=headers,
        json=post_payload
    )
    resp.raise_for_status()

    post_id = resp.headers.get("x-restli-id", "unknown")
    print(f"✅ Post published! ID: {post_id}")
    return resp.json()


# ── Quick test (draft only, no posting) ───────────────────────
if __name__ == "__main__":
    mock_content = {
        "chosen_title": "How Agentic AI Is Reshaping Enterprise Workflows",
        "summary": "Autonomous AI agents are now capable of browsing the web, writing code, and triggering actions across software tools — all without human input at each step. Enterprises are rapidly deploying these systems to automate repetitive knowledge work. Early adopters report 30-50% reductions in time spent on routine tasks.",
        "human_angle": "For working professionals, this means the role of 'doer' is shifting toward 'reviewer and director' — a fundamental change in how value is created at work.",
        "source_url": "https://example.com/agentic-ai"
    }

    post = draft_post(mock_content)
    print("\n" + "="*60)
    print("📄 DRAFT POST:")
    print("="*60)
    print(post)
    print("="*60)
