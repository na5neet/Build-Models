# LinkedIn AI Agent

Automatically researches trending topics, writes a LinkedIn post, generates an image, and publishes — for under $0.01 per run.

## Project Structure

```
linkedin_agent/
├── main.py              ← entry point (orchestrator)
├── research.py          ← Step 1: DuckDuckGo web research
├── content.py           ← Step 2: Claude picks + summarizes topic
├── image_gen.py         ← Step 3: Pollinations.ai image generation
├── linkedin_post.py     ← Step 4+5: draft post + publish to LinkedIn
├── config.py            ← loads all env vars (single source of truth)
├── requirements.txt
├── .env.template        ← copy this to .env and fill in your keys
├── auth/
│   └── linkedin_auth.py ← one-time OAuth setup script
└── output/              ← generated images + run logs (auto-created)
```

## Setup

### 1. Install dependencies
```bash
cd linkedin_agent
pip install -r requirements.txt
```

### 2. Create your .env file
```bash
cp .env.template .env
```
Then open `.env` and fill in:
- `GOOGLE_API_KEY` — from aistudio.google.com/api-keys
- `LINKEDIN_CLIENT_ID` + `LINKEDIN_CLIENT_SECRET` — from your LinkedIn Developer App (see below)
- `POST_NICHE` — e.g. "AI and data analytics" or "product management"

### 3. Create a LinkedIn Developer App
1. Go to https://developer.linkedin.com/
2. Click **Create App**
3. Fill in app name, LinkedIn Company Page, logo
4. Under **Products**, request: **Share on LinkedIn** + **Sign In with LinkedIn using OpenID Connect**
5. Under **Auth** tab → **Redirect URLs** → add: `http://localhost:8080/callback`
6. Copy **Client ID** and **Client Secret** into your `.env`

### 4. Authenticate with LinkedIn (one-time)
```bash
python auth/linkedin_auth.py
```
This opens your browser, you approve the app, and your access token is saved to `.env` automatically. Tokens last 60 days.

## Usage

### Test the pipeline without posting (recommended first run)
```bash
python main.py --dry-run
```

### Run the full pipeline and post to LinkedIn
```bash
python main.py
```

### Test individual modules
```bash
python research.py       # test web research only
python content.py        # test gemini summarization only
python image_gen.py      # test image generation only
python linkedin_post.py  # test post drafting only (no posting)
```

## Cost

| Component | Tool | Cost per run |
|---|---|---|
| Web research | duckduckgo-search | Free |
| Topic selection + summarization | gemini falsh-2.5 | Free |
| Post drafting | gemini flash-2.5 | Free |
| Image generation | Pollinations.ai | Free |
| LinkedIn posting | LinkedIn API | Free |
| **Total** | | **Free** |

Running daily costs ~$0.00/month.
