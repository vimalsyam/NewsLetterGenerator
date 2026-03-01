# AI-Powered Learning Feed Curator

## Description

A personalized daily email digest system that automatically ingests content from Twitter/X and YouTube, scores and ranks each item using GPT-4o against your stated learning goals, and delivers a curated digest to your inbox. The system learns your preferences over time through a simple Useful / Not Useful feedback loop.

**Goal:** Reduce content discovery from 2–3 hours/day to under 30 minutes while increasing learning velocity through context-aware personalization.

---

## How It Works

1. **Configure** — Open the Streamlit UI (`streamlit run streamlit_app.py`) and fill in your learning goals, skill level, topic context, and email preferences.
2. **Ingest** — Every day at 6 AM UTC (via GitHub Actions), the pipeline fetches the latest tweets from your curated Twitter list and recent videos from your YouTube channels.
3. **Score** — GPT-4o scores each item 0–10 for relevance against your Learning Context, and writes a one-sentence justification tied to your specific goals.
4. **Rank** — Items are sorted by score; the top 3 are flagged as "Must-Reads."
5. **Deliver** — A formatted HTML email is sent via Resend. Each item includes Useful / Not Useful feedback links.
6. **Adapt** — Feedback is logged to Supabase. If digest precision drops below 60% for 3 consecutive days, an alert email prompts you to refresh your Learning Context.
7. **Test** — Click **🚀 Get Instant Newsletter** in the Streamlit UI to trigger a full pipeline run immediately.

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│           Streamlit UI :8501 (local)            │
│  streamlit_app.py — setup form + instant send   │
└─────────────────────┬───────────────────────────┘
                      │ HTTP requests
                      ▼
┌─────────────────────────────────────────────────┐
│           FastAPI backend :8000                 │
│  api/main.py                                    │
│  GET  /api/get-context   → Supabase read        │
│  POST /api/update-context → Supabase write      │
│  GET  /api/feedback       → Supabase write      │
│  POST /api/run-pipeline   → pipeline.run()      │
│  /form/*                  → web_form/ (static)  │
└──────────┬──────────────────────┬───────────────┘
           │                      │
           ▼                      ▼
┌──────────────────┐    ┌─────────────────────────────────────────┐
│  Supabase (DB)   │    │            pipeline.py                  │
│                  │◄───│  1. Load learning context               │
│  learning_context│    │  2. Ingest: Twitter (Apify) + YouTube   │
│  digest_runs     │    │  3. Deduplicate + clean                 │
│  feedback_events │    │  4. Score with GPT-4o (batch)           │
│  raw_items_cache │    │  5. Rank, flag top 3 Must-Reads         │
└──────────────────┘    │  6. Render HTML email (Jinja2)          │
                        │  7. Send via Resend                     │
                        │  8. Log run + precision check           │
                        └────────────┬────────────────────────────┘
                                     │ runs daily at 6 AM UTC
                        ┌────────────▼────────────┐
                        │    GitHub Actions cron   │
                        └─────────────────────────┘

Feedback loop:
  Email "Useful" link → FastAPI GET /api/feedback → Supabase feedback_events
  Email "Not Useful" link → FastAPI GET /api/feedback → Supabase feedback_events

Context updates (web):
  Browser /form → FastAPI POST /api/update-context → Supabase learning_context
```

---

## Project Structure

```
NewsLetterGenerator/
│
├── streamlit_app.py              # Local UI: setup form + instant send button
├── pipeline.py                   # Main orchestrator (called by GitHub Actions & UI)
├── config.py                     # Centralised env var loader + pipeline constants
├── requirements.txt
├── .env.example                  # Template — copy to .env and fill in values
│
├── api/
│   ├── __init__.py
│   └── main.py                   # FastAPI app: feedback, context, pipeline trigger
│
├── ingestion/
│   ├── twitter_apify.py          # Fetch tweets via Apify actor (24h window)
│   └── youtube_api.py            # Fetch videos via YouTube Data API v3 (24h window)
│
├── processing/
│   ├── deduplicator.py           # URL normalisation + set-based dedup
│   └── cleaner.py                # Strip HTML, truncate, filter non-English
│
├── scoring/
│   └── gpt_scorer.py             # Batch GPT-4o scoring: relevance 0-10 + justification
│
├── digest/
│   ├── ranker.py                 # Sort by score, assign item IDs, flag Must-Reads
│   ├── formatter.py              # Jinja2 template renderer + feedback URL injector
│   └── templates/
│       ├── top3.html             # Default: top 3 highlighted + remaining items
│       ├── by_source.html        # Grouped: Twitter / YouTube sections
│       └── by_topic.html         # Themed: keyword-detected topic sections
│
├── delivery/
│   └── resend_client.py          # Send HTML digest + plain-text alerts via Resend
│
├── storage/
│   ├── supabase_client.py        # All DB reads/writes (singleton client)
│   └── supabase_schema.sql       # Run once in Supabase SQL editor to create tables
│
├── monitoring/
│   └── precision_monitor.py      # Alert when precision < 60% for 3 consecutive days
│
├── web_form/
│   ├── index.html                # Learning Context form (served by FastAPI at /form)
│   └── submit.js                 # Pre-populate + POST to FastAPI endpoint
│
└── .github/
    └── workflows/
        └── daily_digest.yml      # Cron: 6 AM UTC daily + manual workflow_dispatch
```

---

## Setup

### Prerequisites

- Python 3.12+
- Accounts: [Supabase](https://supabase.com) (free), [Resend](https://resend.com) (free), [Apify](https://apify.com), [OpenAI](https://platform.openai.com), [Google Cloud](https://console.cloud.google.com) (YouTube API)

### 1. Clone and install

```bash
git clone https://github.com/vimalsyam/NewsLetterGenerator.git
cd NewsLetterGenerator
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in all values (see Environment Variables section below)
```

### 3. Create Supabase tables

1. Create a new project at [supabase.com](https://supabase.com)
2. Open the SQL editor and run the full contents of `storage/supabase_schema.sql`
3. Copy your **Project URL** and **service_role** key into `.env`

### 4. Start the FastAPI backend

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
# API docs available at http://localhost:8000/docs
# Web form available at http://localhost:8000/form
```

### 5. Start the Streamlit UI

Open a second terminal:

```bash
streamlit run streamlit_app.py
# Opens at http://localhost:8501
```

Fill in your learning goals, email, and delivery preferences, then click **Save & Activate**.

### 6. Test end-to-end

Click **🚀 Get Instant Newsletter** to trigger a full pipeline run immediately. Check your inbox — the digest should arrive within 1–3 minutes.

---

## Deployment

### GitHub Actions (automated daily runs)

1. Push the repository to GitHub.
2. Go to **Settings → Secrets and variables → Actions** and add all secrets from the table below.
3. The workflow at `.github/workflows/daily_digest.yml` runs at **6:00 AM UTC** every day.
4. You can also trigger it manually: **Actions → Daily Learning Digest → Run workflow**.

### FastAPI backend (feedback endpoint + web form)

The FastAPI server replaces both Vercel and GitHub Pages. Run it locally or deploy it to any server/VPS:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

- The **web form** is served at `http://your-server:8000/form` — no GitHub Pages needed.
- **Feedback links** in emails point to `GET /api/feedback` on this same server.

Set `FEEDBACK_BASE_URL` and `API_BASE_URL` in your `.env` to the server's public URL (e.g. an ngrok tunnel or VPS address) so that feedback links in emails resolve correctly from outside your local network.

---

## Environment Variables

All variables are required unless marked optional.

| Variable | Description |
|---|---|
| `APIFY_API_TOKEN` | Apify API token for Twitter scraping |
| `TWITTER_LIST_URL` | Full URL of the Twitter list to scrape (e.g. `https://twitter.com/i/lists/123`) |
| `YOUTUBE_API_KEY` | Google Cloud API key with YouTube Data API v3 enabled |
| `YOUTUBE_CHANNEL_IDS` | Comma-separated YouTube channel IDs (e.g. `UCxxxxxx,UCyyyyyy`) |
| `OPENAI_API_KEY` | OpenAI API key (GPT-4o) |
| `RESEND_API_KEY` | Resend API key for email delivery |
| `SENDER_EMAIL` | Verified sender address in Resend (e.g. `digest@yourdomain.com`) |
| `RECIPIENT_EMAIL` | Default recipient (overridden by Learning Context if set via UI) |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_KEY` | Supabase `service_role` key (not the anon key) |
| `FEEDBACK_BASE_URL` | FastAPI server public URL — used in email feedback links (e.g. `http://your-server:8000`) |
| `API_BASE_URL` | FastAPI server URL for Streamlit to call. Default: `http://localhost:8000` |
| `TWITTER_MAX_ITEMS` | *(optional)* Max tweets to fetch per run. Default: `50` |
| `YOUTUBE_MAX_RESULTS` | *(optional)* Max videos per channel per run. Default: `10` |
| `OPENAI_MODEL` | *(optional)* OpenAI model to use. Default: `gpt-4o` |
| `TOP_N` | *(optional)* Max items in digest. Default: `15` |
| `MUST_READ_COUNT` | *(optional)* Number of Must-Read items. Default: `3` |
| `PRECISION_THRESHOLD` | *(optional)* Alert threshold (0–1). Default: `0.6` |
| `PRECISION_WINDOW_DAYS` | *(optional)* Rolling window for precision check. Default: `3` |

---

## Database Schema

Run `storage/supabase_schema.sql` in the Supabase SQL editor to create all tables.

### `learning_context`
Single-row table (id = 1) storing the user's personalization settings.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER | Always 1 (single user) |
| `title` | TEXT | Short topic name (e.g. "MCP Basics") |
| `learning_goals` | TEXT | What the user wants to learn |
| `skill_level` | TEXT | `beginner` / `intermediate` / `advanced` |
| `digest_format` | TEXT | `top3` / `by_source` / `by_topic` |
| `learning_methodology` | JSONB | `{learning_style, depth_preference, consumption_habits}` |
| `skill_levels` | JSONB | Per-topic skill levels (legacy, kept for scoring) |
| `depth_preference` | TEXT | `quick_wins` / `deep_dives` / `mixed_with_flags` |
| `time_availability` | TEXT | e.g. `"30 mins/day"` |
| `project_context` | TEXT | What the user is currently building |
| `delivery_method` | TEXT | `email` (default) |
| `recipient_email` | TEXT | Override for `RECIPIENT_EMAIL` env var |
| `delivery_interval` | TEXT | `daily` / `weekly` (weekly sends on Mondays) |
| `last_updated` | TIMESTAMPTZ | Timestamp of last context save |

### `digest_runs`
One row per pipeline execution.

| Column | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `digest_id` | TEXT | `digest-YYYY-MM-DD` (unique per day) |
| `run_date` | DATE | Date of the run |
| `items_scored` | INTEGER | Total items sent to GPT-4o |
| `items_sent` | INTEGER | Items included in the digest email |
| `format_used` | TEXT | Digest format used (`top3` / `by_source` / `by_topic`) |
| `status` | TEXT | `success` / `partial` / `failed` |
| `error_message` | TEXT | Error detail if status is not `success` |
| `created_at` | TIMESTAMPTZ | Run timestamp |

### `feedback_events`
One row per Useful / Not Useful click from the email.

| Column | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `item_id` | TEXT | `MD5(url)[:12]` — deterministic, stable per URL |
| `digest_id` | TEXT | Links to `digest_runs.digest_id` |
| `item_title` | TEXT | Title of the item (for readability) |
| `item_url` | TEXT | Source URL |
| `value` | TEXT | `useful` or `not_useful` |
| `clicked_at` | TIMESTAMPTZ | Click timestamp |

### `raw_items_cache`
One row per source. Stores last-run raw data for API failure fallback.

| Column | Type | Description |
|---|---|---|
| `source` | TEXT | `twitter` or `youtube` (primary key) |
| `items_json` | JSONB | Array of raw item objects from last successful run |
| `cached_at` | TIMESTAMPTZ | When the cache was last written |

---

## API Endpoints

These are the four FastAPI endpoints served by `api/main.py`. Run the server with `uvicorn api.main:app --port 8000`. Auto-generated interactive docs are available at `http://localhost:8000/docs`.

### `GET /api/feedback`

Logs a user's feedback click (Useful / Not Useful) to Supabase.

**Query parameters:**

| Parameter | Required | Description |
|---|---|---|
| `item_id` | Yes | MD5-based item identifier |
| `digest_id` | Yes | e.g. `digest-2026-03-01` |
| `value` | Yes | `useful` or `not_useful` |
| `title` | No | Item title (for readability in DB) |

**Response:** `200 OK` — styled "Thank you" HTML page.

**Example:**
```
GET /api/feedback?item_id=a1b2c3d4e5f6&digest_id=digest-2026-03-01&value=useful&title=My+Article
```

---

### `POST /api/run-pipeline`

Triggers a full digest pipeline run immediately (bypasses the daily interval check). Used by the Streamlit "🚀 Get Instant Newsletter" button. Blocks until the run completes (~1–3 min).

**Response:**
- `200 OK` → `{"status": "completed"}`
- `500 Internal Server Error` → pipeline exception propagated

---

### `POST /api/update-context`

Updates the user's Learning Context in Supabase. Used by the web form at `/form`.

**Request body (JSON):** Any subset of the `learning_context` columns.

```json
{
  "learning_goals": "Build a research agent with MCP and citation",
  "digest_format": "top3",
  "skill_level": "intermediate",
  "project_context": "Shipping MVP by end of March",
  "depth_preference": "deep_dives",
  "recipient_email": "you@example.com",
  "delivery_interval": "daily",
  "learning_methodology": {
    "learning_style": "build_first",
    "depth_preference": "deep_dives"
  }
}
```

**Response:**
- `200 OK` → `{"success": true}`
- `400 Bad Request` → `{"error": "..."}`

---

### `GET /api/get-context`

Returns the current Learning Context row as JSON. Used by the web form at `/form` to pre-populate fields, and by the Streamlit UI on startup.

**Response:** Full `learning_context` row as JSON.

---

## Cost Tracking & Budget Limits

### Monthly cost estimates (single user)

| Service | Usage | Est. Monthly Cost |
|---|---|---|
| **OpenAI GPT-4o** | ~20 items/day × 30 days = 600 items. ~1K tokens input + 200 tokens output per item = ~720K tokens/month | ~$14–25 |
| **Apify** | Twitter scraping: ~50 tweets/day × 30 = 1,500 tweets/month | ~$2–6 |
| **Resend** | 1 email/day = ~30/month (well within free tier: 3,000/month) | **Free** |
| **Supabase** | Minimal reads/writes per day (well within free tier: 500 MB DB, 2GB bandwidth) | **Free** |
| **YouTube API** | ~10 videos × N channels/day. Free quota: 10,000 units/day; a `search.list` costs 100 units | **Free** |
| **FastAPI (uvicorn)** | Runs locally or on any VPS alongside the Streamlit UI | **Free** |
| **GitHub Actions** | 1 run/day × ~5 min = ~150 min/month (free tier: 2,000 min/month) | **Free** |
| **Total** | | **~$16–31/month** |

### Controlling OpenAI spend

- The pipeline makes **one batch GPT-4o call** per day (all items in a single request). This is the primary cost driver.
- Switch to **GPT-4o-mini** for lower costs (~10× cheaper): set `OPENAI_MODEL=gpt-4o-mini` in your `.env` or GitHub secrets. Quality trade-off is minimal for scoring/ranking tasks.
- Reduce `TOP_N` (default 15) or `TWITTER_MAX_ITEMS` (default 50) to score fewer items per run.

### Controlling Apify spend

- Apify charges ~$0.40–4.00 per 1,000 tweets depending on your plan.
- Reduce `TWITTER_MAX_ITEMS` (default 50) to limit scraping volume.
- If Twitter content is less important to you, set a very low `TWITTER_MAX_ITEMS` (e.g. 10) or pause the ingestion by removing `TWITTER_LIST_URL` from secrets temporarily.

### Free tier limits to watch

| Service | Limit | Action if exceeded |
|---|---|---|
| YouTube API | 10,000 units/day | Reduce number of channels or `YOUTUBE_MAX_RESULTS` |
| Supabase DB | 500 MB storage | Feedback events auto-expire after 30 days (implement via cron or Supabase scheduled function) |
| GitHub Actions | 2,000 min/month | Well within limits for a single daily run |
| Resend | 3,000 emails/month (free) | No action needed for single-user use |
