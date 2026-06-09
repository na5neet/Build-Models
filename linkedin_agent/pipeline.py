"""
pipeline.py
-----------
Generator-based pipeline for the web interface.

Instead of printing to the terminal, each step YIELDS a progress event
as a dict. The Flask app streams these events to the browser in real time
using Server-Sent Events (SSE).

Why a generator?
  A regular function runs to completion before returning anything.
  A generator (using `yield`) can pause and hand data back to the caller
  mid-execution — perfect for streaming live progress to a webpage.

Event dict format:
  { "step": "research", "status": "ok", "message": "Found 5 topics" }
  { "step": "done", "status": "ok", "data": { ...full results... } }
  { "step": "error", "status": "error", "message": "..." }
"""

import json
from datetime import datetime
from pathlib import Path

from research      import fetch_trending_topics
from content       import pick_and_summarize
from image_gen     import generate_image
from linkedin_post import draft_post, post_to_linkedin


BASE_OUTPUT = Path(__file__).parent / "output"


def run(niche: str):
    """
    Generator that runs the full pipeline and yields progress events.

    Usage:
        for event in pipeline.run("AI and data analytics"):
            print(event)
    """

    # Create a timestamped folder for this run's outputs
    run_id     = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir    = BASE_OUTPUT / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    image_path = run_dir / "post_image.jpg"
    log_path   = run_dir / "run_data.json"

    try:
        # ── Step 1: Research ──────────────────────────────────
        yield {"step": "research", "status": "running", "message": f"Searching for trending topics in '{niche}'..."}
        topics = fetch_trending_topics(niche=niche)
        yield {"step": "research", "status": "ok", "message": f"Found {len(topics)} candidate topics"}

        # ── Step 2: Pick & summarize ──────────────────────────
        yield {"step": "content", "status": "running", "message": "Asking Gemini to pick the best topic..."}
        content = pick_and_summarize(topics, niche=niche)
        yield {"step": "content", "status": "ok", "message": f"Selected: {content['chosen_title'][:60]}..."}

        # ── Step 3: Generate image ────────────────────────────
        yield {"step": "image", "status": "running", "message": "Generating image with Pollinations (FLUX)..."}
        generate_image(content["image_prompt"], output_path=image_path)
        yield {"step": "image", "status": "ok", "message": "Image generated successfully"}

        # ── Step 4: Draft post ────────────────────────────────
        yield {"step": "draft", "status": "running", "message": "Drafting LinkedIn post with Gemini..."}
        post_text = draft_post(content)
        yield {"step": "draft", "status": "ok", "message": "Post drafted"}

        # ── Save run data ─────────────────────────────────────
        run_data = {
            "run_id":        run_id,
            "niche":         niche,
            "chosen_title":  content["chosen_title"],
            "source_url":    content["source_url"],
            "post_text":     post_text,
            "image_path":    str(image_path),
        }
        log_path.write_text(json.dumps(run_data, indent=2))

        # ── Final done event ──────────────────────────────────
        yield {"step": "done", "status": "ok", "data": run_data}

    except Exception as e:
        yield {"step": "error", "status": "error", "message": str(e)}


def publish(run_id: str):
    """
    Load a completed run's data and post it to LinkedIn.
    Returns the LinkedIn API response.
    """
    log_path = BASE_OUTPUT / run_id / "run_data.json"
    if not log_path.exists():
        raise FileNotFoundError(f"No run found with ID: {run_id}")

    run_data   = json.loads(log_path.read_text())
    post_text  = run_data["post_text"]
    image_path = Path(run_data["image_path"])

    return post_to_linkedin(post_text, image_path)


def get_history(limit: int = 10) -> list[dict]:
    """
    Return a list of past runs (most recent first) for the history section.
    """
    if not BASE_OUTPUT.exists():
        return []

    runs = []
    for run_dir in sorted(BASE_OUTPUT.iterdir(), reverse=True):
        log_path = run_dir / "run_data.json"
        if not log_path.exists():
            continue
        try:
            data = json.loads(log_path.read_text())
            runs.append({
                "run_id":       data["run_id"],
                "niche":        data.get("niche", ""),
                "chosen_title": data.get("chosen_title", ""),
                "post_preview": data.get("post_text", "")[:120] + "...",
                "has_image":    Path(data.get("image_path", "")).exists(),
            })
        except Exception:
            continue
        if len(runs) >= limit:
            break

    return runs
