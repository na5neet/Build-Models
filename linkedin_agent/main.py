"""
main.py
-------
ORCHESTRATOR — The Agent Pipeline

This is the entry point. It wires all 5 modules together in sequence:

  research.py     → fetch_trending_topics()
       ↓
  content.py      → pick_and_summarize()
       ↓
  image_gen.py    → generate_image()
       ↓
  linkedin_post.py → draft_post()
       ↓
  linkedin_post.py → post_to_linkedin()

HOW TO RUN:
  python main.py              ← regular run: research a topic and post it
  python main.py --dry-run    ← test everything EXCEPT the actual LinkedIn post
  python main.py --launch     ← special first post: announces the agent itself
  python main.py --launch --dry-run  ← preview the launch post without posting
"""

import sys
import json
from pathlib import Path
from datetime import datetime

# Our modules
from research      import fetch_trending_topics
from content       import pick_and_summarize
from image_gen     import generate_image
from linkedin_post import draft_post, post_to_linkedin
from launch_post   import draft_launch_post


def run(dry_run: bool = False, launch_mode: bool = False):
    """
    Execute the LinkedIn agent pipeline.

    launch_mode=True  → skips research; posts about the agent itself
    dry_run=True      → skips the LinkedIn publish step (safe for testing)
    """

    print("\n" + "="*60)
    print("🤖 LinkedIn AI Agent — Starting Pipeline")
    mode_label = "LAUNCH POST" if launch_mode else "REGULAR POST"
    print(f"   Mode: {mode_label}" + (" [DRY RUN]" if dry_run else ""))
    print("="*60 + "\n")

    if launch_mode:
        # ── Launch mode: post is about the agent itself ───────
        print("📌 STEP 1-2: Generating launch post content (skipping research)...")
        launch = draft_launch_post()
        post_text    = launch["post_text"]
        image_prompt = launch["image_prompt"]
        log_topic    = "LAUNCH: AI Agent announcement"
        source_url   = ""
        print()

        print("📌 STEP 3: Generating image...")
        image_path = generate_image(image_prompt)
        print()

    else:
        # ── Regular mode: research → summarize → draft ────────
        print("📌 STEP 1: Researching trending topics...")
        topics = fetch_trending_topics()
        print()

        print("📌 STEP 2: Picking best topic and summarizing...")
        content = pick_and_summarize(topics)
        print()

        print("📌 STEP 3: Generating image...")
        image_path = generate_image(content["image_prompt"])
        print()

        print("📌 STEP 4: Drafting LinkedIn post...")
        post_text  = draft_post(content)
        log_topic  = content["chosen_title"]
        source_url = content["source_url"]
        print()

    # ── Always show the draft ─────────────────────────────────
    print("="*60)
    print("📄 FINAL POST DRAFT:")
    print("="*60)
    print(post_text)
    print("="*60)
    print(f"\n🖼️  Image: {image_path}")
    if source_url:
        print(f"🔗 Source: {source_url}")
    print()

    # ── Post to LinkedIn (unless dry run) ─────────────────────
    if dry_run:
        print("⏭️  [DRY RUN] Skipping LinkedIn publish step.")
        print("   Re-run without --dry-run to actually post.\n")
    else:
        step = "STEP 4" if launch_mode else "STEP 5"
        print(f"📌 {step}: Publishing to LinkedIn...")
        post_to_linkedin(post_text, image_path)
        print()

    # ── Save run log ──────────────────────────────────────────
    log_dir = Path(__file__).parent / "output"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, "w") as f:
        json.dump({
            "timestamp":  datetime.now().isoformat(),
            "mode":       "launch" if launch_mode else "regular",
            "dry_run":    dry_run,
            "topic":      log_topic,
            "source_url": source_url,
            "post_text":  post_text,
            "image_path": str(image_path),
        }, f, indent=2)

    print(f"📁 Run log saved → {log_file}")
    print("\n✅ Pipeline complete!")


if __name__ == "__main__":
    is_dry_run    = "--dry-run" in sys.argv
    is_launch     = "--launch"  in sys.argv
    run(dry_run=is_dry_run, launch_mode=is_launch)
