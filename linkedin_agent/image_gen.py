"""
image_gen.py
------------
MODULE 3 — Image Generation (Pollinations.ai with FLUX)

What it does:
  Calls Pollinations.ai's free API to generate a clean, professional
  LinkedIn-ready image using the FLUX model under the hood.

Why Pollinations still works well when prompted correctly:
  - Pollinations runs FLUX.1 internally — same model as Hugging Face
  - The previous bad output was a prompting problem, not a model problem
  - FLUX is very sensitive to prompt structure:
      BAD:  "AI technology concept, no text"
      GOOD: explicit style words FIRST, strong negative param, no contradictions

Key improvements in this version:
  1. Style descriptors come FIRST in the prompt (FLUX weights early tokens heavily)
  2. Negative prompt passed as a URL parameter (hard constraint, not a suggestion)
  3. We explicitly avoid asking for "illustration" AND "realistic" in the same prompt
  4. seed=-1 gives a fresh image every run
  5. Wider timeout (90s) handles occasional slow responses

How to test this module alone:
  python image_gen.py

Output:
  Saves the image to ./output/post_image.jpg
"""

import time
import requests
from pathlib import Path


OUTPUT_DIR  = Path(__file__).parent / "output"
OUTPUT_FILE = OUTPUT_DIR / "post_image.jpg"


# These negative terms are sent as a hard constraint to the model.
# Putting "no text" only in the positive prompt is often ignored by FLUX —
# the negative parameter is a separate conditioning signal that actually works.
NEGATIVE_PROMPT = (
    "text, words, letters, numbers, typography, watermark, signature, "
    "caption, label, title, heading, font, writing, characters, "
    "ugly, blurry, distorted, deformed, low quality, noisy, grainy, "
    "photorealistic, photograph, human face, portrait, people"
)


def generate_image(prompt: str, retries: int = 3) -> Path:
    """
    Generate an image via Pollinations.ai (FLUX model).

    Prompt engineering strategy for FLUX:
      - Lead with the STYLE ("flat vector illustration, isometric, minimal")
      - Then the SUBJECT (what the image is about)
      - Then QUALITY modifiers ("clean, professional, balanced")
      - Never mix contradictory styles ("cartoon AND photorealistic")
      - The negative param handles exclusions — keep positives purely positive

    Returns the local path to the saved image.
    """
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Style-first prompt structure — FLUX responds much better this way
    styled_prompt = (
        "isometric flat vector illustration, "           # style FIRST
        "soft pastel blue and warm cream color palette, "
        "clean white background, minimal geometric shapes, "
        f"{prompt}, "                                    # subject in the middle
        "professional corporate design, balanced composition, "
        "subtle depth, high quality render"              # quality LAST
    )

    encoded_prompt   = requests.utils.quote(styled_prompt)
    encoded_negative = requests.utils.quote(NEGATIVE_PROMPT)

    # Pollinations URL parameters:
    #   model=flux      → use FLUX (their best model)
    #   nologo=true     → remove Pollinations watermark
    #   seed=-1         → random seed = fresh image each run
    #   enhance=true    → Pollinations applies prompt enhancement (helps quality)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        f"?negative={encoded_negative}"
        f"&width=1216&height=684"
        f"&model=flux&nologo=true&seed=-1&enhance=true"
    )

    print(f"🎨 Generating image via Pollinations (FLUX)...")
    print(f"   Style: isometric flat vector, pastel palette")
    print(f"   Subject: {prompt[:70]}...")

    wait = 15
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, stream=True, timeout=90)
            response.raise_for_status()

            # Sanity check: make sure we got an image, not an HTML error page
            content_type = response.headers.get("Content-Type", "")
            if "image" not in content_type:
                raise ValueError(f"Expected image response, got: {content_type}")

            with open(OUTPUT_FILE, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            size_kb = OUTPUT_FILE.stat().st_size // 1024
            print(f"✅ Image saved → {OUTPUT_FILE} ({size_kb} KB)")
            return OUTPUT_FILE

        except Exception as e:
            if attempt < retries:
                print(f"   ⚠️  Attempt {attempt}/{retries} failed: {e}. Retrying in {wait}s...")
                time.sleep(wait)
                wait += 10
            else:
                raise


# ── Quick test ─────────────────────────────────────────────────
if __name__ == "__main__":
    # Test with three different subject prompts to judge quality
    subjects = [
        "AI data pipeline with connected glowing nodes flowing left to right",
        "cloud computing infrastructure with floating geometric data cubes",
        "business analytics dashboard with abstract chart elements",
    ]

    print("Testing 3 different prompts — compare the output images:\n")
    for i, subject in enumerate(subjects, 1):
        print(f"--- Test {i}/3 ---")
        OUTPUT_FILE = OUTPUT_DIR / f"test_image_{i}.jpg"
        path = generate_image(subject)
        print(f"   Saved: {path.name}\n")

    print(f"\n🖼️  Compare images in: {OUTPUT_DIR.resolve()}")
    print("Pick the style you like and tell me — we can tune the prompt further.")
