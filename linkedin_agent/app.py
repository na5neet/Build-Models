"""
app.py
------
Flask web server for the LinkedIn AI Agent.

Routes:
  GET  /                      → main web page
  POST /generate              → run pipeline, stream progress via SSE
  POST /publish/<run_id>      → post a completed run to LinkedIn
  GET  /output/<run_id>/image → serve the generated image
  GET  /history               → return JSON list of past runs

What is SSE (Server-Sent Events)?
  A browser can open a persistent HTTP connection and receive a stream
  of events from the server — without polling. Each event is a line:
    data: {"step": "research", "status": "ok", ...}\n\n
  The browser's EventSource API handles this automatically.
  It's simpler than WebSockets for one-way server→client streaming.

HOW TO RUN:
  python app.py
  Then open http://localhost:5000 in your browser.
"""

import json
from pathlib import Path
from flask import Flask, render_template, request, Response, jsonify, send_file
import pipeline

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    """
    Runs the pipeline and streams progress back as Server-Sent Events.

    The client POSTs JSON: {"niche": "AI and data analytics"}
    The server responds with a text/event-stream where each line is:
      data: <json>\n\n
    """
    niche = request.json.get("niche", "").strip()
    if not niche:
        return jsonify({"error": "Niche is required"}), 400

    def event_stream():
        for event in pipeline.run(niche):
            # SSE format requires "data: " prefix and double newline
            yield f"data: {json.dumps(event)}\n\n"

    return Response(event_stream(), mimetype="text/event-stream")


@app.route("/publish/<run_id>", methods=["POST"])
def publish(run_id):
    """Publish a generated post to LinkedIn."""
    try:
        pipeline.publish(run_id)
        return jsonify({"status": "ok", "message": "Posted to LinkedIn!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/output/<run_id>/image")
def serve_image(run_id):
    """Serve the generated image for a specific run."""
    image_path = Path(__file__).parent / "output" / run_id / "post_image.jpg"
    if not image_path.exists():
        return "Image not found", 404
    return send_file(image_path, mimetype="image/jpeg")


@app.route("/history")
def history():
    """Return JSON list of past runs for the history section."""
    return jsonify(pipeline.get_history())


if __name__ == "__main__":
    print("\n🌐 LinkedIn AI Agent — Web Interface")
    print("   Open http://localhost:5000 in your browser\n")
    app.run(debug=True, port=5000)
