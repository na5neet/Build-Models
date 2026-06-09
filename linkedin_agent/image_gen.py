"""
image_gen.py
------------
MODULE 3 — Image Generation (Unsplash photo + Pillow text overlay)

Approach:
  1. Extract keywords from the topic prompt
  2. Fetch a relevant high-quality photo from Unsplash API (free, 50 req/hour)
  3. Resize to LinkedIn dimensions (1200x628)
  4. Apply a dark gradient overlay so text is readable
  5. Render the topic headline in clean white text
  6. Falls back to pure Pillow design if Unsplash is unavailable

Why Unsplash?
  - Real professional photography → looks great
  - Content-relevant (searched by keyword)
  - Completely free, no credit card
  - 50 requests/hour on free tier

Setup (one-time, 2 minutes):
  1. Go to https://unsplash.com/developers
  2. Click "New Application", accept terms
  3. Fill in app name + description (anything)
  4. Copy the "Access Key"
  5. Add to .env: UNSPLASH_ACCESS_KEY=your_key

How to test:
  python image_gen.py
"""

import io
import random
import textwrap
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from config import UNSPLASH_ACCESS_KEY

OUTPUT_DIR  = Path(__file__).parent / "output"
OUTPUT_FILE = OUTPUT_DIR / "post_image.jpg"

WIDTH, HEIGHT = 1200, 628


def _get_font(size: int):
    for path in [
        "C:/Windows/Fonts/segoeuib.ttf",   # Segoe UI Bold
        "C:/Windows/Fonts/arialbd.ttf",     # Arial Bold
        "C:/Windows/Fonts/calibrib.ttf",    # Calibri Bold
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _extract_keywords(prompt: str) -> str:
    """
    Pull 2-3 meaningful keywords from the prompt for Unsplash search.
    Simple word-frequency approach — no LLM needed.
    """
    stopwords = {"the","a","an","and","or","of","in","on","for","to","is",
                 "are","with","how","why","what","this","that","these","those",
                 "from","by","at","as","into","its","it","be","has","have",
                 "been","will","can","about","their","your","our","was","were"}
    words = [w.strip(".,:-()[]") for w in prompt.lower().split()]
    keywords = [w for w in words if w not in stopwords and len(w) > 3]
    # Take first 3 meaningful words
    return " ".join(keywords[:3])


def _fetch_unsplash_photo(keywords: str) -> Image.Image | None:
    """Download a random relevant photo from Unsplash."""
    if not UNSPLASH_ACCESS_KEY:
        return None
    try:
        resp = requests.get(
            "https://api.unsplash.com/photos/random",
            params={
                "query":       keywords,
                "orientation": "landscape",
                "content_filter": "high",
            },
            headers={"Authorization": f"Client-ID {UNSPLASH_ACCESS_KEY}"},
            timeout=15,
        )
        resp.raise_for_status()
        photo_url = resp.json()["urls"]["regular"]   # ~1080px wide

        img_resp = requests.get(photo_url, timeout=30)
        img_resp.raise_for_status()
        return Image.open(io.BytesIO(img_resp.content)).convert("RGB")
    except Exception as e:
        print(f"   ⚠️  Unsplash fetch failed: {e}")
        return None


def _apply_overlay_and_text(photo: Image.Image, headline: str) -> Image.Image:
    """
    Resize photo to LinkedIn dimensions, apply dark overlay, render text.

    The overlay is a gradient from transparent at the top to 75% dark at
    the bottom — keeps the photo visible while making text always readable.
    """
    # Crop/resize to exact LinkedIn dimensions (cover-fit)
    img = photo.copy()
    img_ratio   = img.width / img.height
    target_ratio = WIDTH / HEIGHT

    if img_ratio > target_ratio:
        new_h = HEIGHT
        new_w = int(HEIGHT * img_ratio)
    else:
        new_w = WIDTH
        new_h = int(WIDTH / img_ratio)

    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - WIDTH) // 2
    top  = (new_h - HEIGHT) // 2
    img  = img.crop((left, top, left + WIDTH, top + HEIGHT))

    # Subtle blur to push focus to the text
    img = img.filter(ImageFilter.GaussianBlur(radius=1.5))

    # Dark overlay using RGBA compositing — this is the correct Pillow approach
    # PIL ignores alpha when drawing on RGB images, so we must use RGBA + paste
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ov_draw = ImageDraw.Draw(overlay)

    # Gradient: lighter at top (alpha=80), darker at bottom (alpha=170)
    for y in range(HEIGHT):
        alpha = int(80 + (y / HEIGHT) * 90)
        ov_draw.line([(0, y), (WIDTH, y)], fill=(0, 0, 0, alpha))

    img = img.convert("RGBA")
    img = Image.alpha_composite(img, overlay)
    img = img.convert("RGB")

    draw = ImageDraw.Draw(img)

    # Left accent bar
    draw.rectangle([0, 0, 6, HEIGHT], fill=(255, 255, 255))

    # Headline text — wrapped, centered vertically in lower 55% of image
    lines   = textwrap.wrap(headline.strip().rstrip(".,"), width=36)[:3]
    t_font  = _get_font(56)
    line_h  = 68
    block_h = len(lines) * line_h
    y_start = int(HEIGHT * 0.42) - block_h // 2   # center in lower area

    for i, line in enumerate(lines):
        bbox  = draw.textbbox((0, 0), line, font=t_font)
        text_w = bbox[2] - bbox[0]
        x = (WIDTH - text_w) // 2
        y = y_start + i * line_h
        # Shadow
        draw.text((x + 2, y + 2), line, font=t_font, fill=(0, 0, 0))
        draw.text((x, y), line, font=t_font, fill="white")

    # Bottom bar
    draw.rectangle([0, HEIGHT - 48, WIDTH, HEIGHT], fill=(0, 0, 0))
    small = _get_font(20)
    draw.text((20, HEIGHT - 34),
              "AI Generated  •  LinkedIn AI Agent  •  Photo: Unsplash",
              font=small, fill=(180, 180, 180))

    return img


def _pillow_fallback(headline: str, out_file: Path) -> Path:
    """Pure Pillow design when Unsplash is unavailable."""
    PALETTES = [
        ("#0f2942", "#1a73e8", "#4fc3f7"),
        ("#1a1a2e", "#e94560", "#f5a623"),
        ("#0d3b2e", "#00c896", "#7fffd4"),
        ("#2d1b69", "#7c4dff", "#b39ddb"),
        ("#1c2331", "#00b4d8", "#90e0ef"),
    ]
    bg, accent1, accent2 = random.choice(PALETTES)
    img  = Image.new("RGB", (WIDTH, HEIGHT), bg)
    draw = ImageDraw.Draw(img)

    for cx, cy, r, color in [(WIDTH*0.85, HEIGHT*0.15, 220, accent1),
                              (WIDTH*0.10, HEIGHT*0.80, 180, accent2),
                              (WIDTH*0.75, HEIGHT*0.85, 140, accent2)]:
        ov = Image.new("RGB", (WIDTH, HEIGHT), bg)
        ImageDraw.Draw(ov).ellipse([cx-r, cy-r, cx+r, cy+r], fill=color)
        img = Image.blend(img, ov, 0.18)
        draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 6, HEIGHT], fill=accent1)
    draw.rectangle([0, HEIGHT-48, WIDTH, HEIGHT], fill=accent1)
    draw.text((20, HEIGHT-34), "AI Generated  •  LinkedIn AI Agent",
              font=_get_font(20), fill="white")

    lines  = textwrap.wrap(headline.strip().rstrip(".,"), width=34)[:3]
    t_font = _get_font(56)
    line_h = 68
    y_start = (HEIGHT - 48 - len(lines)*line_h) // 2 - 10
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0,0), line, font=t_font)
        x = (WIDTH - (bbox[2]-bbox[0])) // 2
        y = y_start + i * line_h
        draw.text((x+2, y+2), line, font=t_font, fill="#00000080")
        draw.text((x, y), line, font=t_font, fill="white")

    img.save(out_file, "JPEG", quality=92)
    return out_file


def generate_image(prompt: str, retries: int = 3, output_path: Path = None) -> Path:
    out_file = output_path if output_path else OUTPUT_FILE
    out_file.parent.mkdir(parents=True, exist_ok=True)

    print(f"🎨 Generating image...")

    if UNSPLASH_ACCESS_KEY:
        keywords = _extract_keywords(prompt)
        print(f"   Searching Unsplash for: '{keywords}'")
        photo = _fetch_unsplash_photo(keywords)
        if photo:
            img = _apply_overlay_and_text(photo, prompt)
            img.save(out_file, "JPEG", quality=92)
            size_kb = out_file.stat().st_size // 1024
            print(f"✅ Image saved → {out_file} ({size_kb} KB)")
            return out_file
        print("   Falling back to Pillow design...")
    else:
        print("   No UNSPLASH_ACCESS_KEY set — using Pillow design.")
        print("   (Get a free key at https://unsplash.com/developers)")

    _pillow_fallback(prompt, out_file)
    size_kb = out_file.stat().st_size // 1024
    print(f"✅ Image saved → {out_file} ({size_kb} KB)")
    return out_file


if __name__ == "__main__":
    path = generate_image("How Agentic AI Is Reshaping Enterprise Workflows in 2025")
    print(f"\n🖼️  Open: {path.resolve()}")
