-- Run this SQL in your Supabase project's SQL editor to create all required tables.

-- Single-row user learning context
CREATE TABLE IF NOT EXISTS learning_context (
  id                   INTEGER PRIMARY KEY DEFAULT 1,
  learning_goals       TEXT NOT NULL,
  digest_format        TEXT NOT NULL DEFAULT 'top3',
  learning_methodology JSONB,
  skill_levels         JSONB,
  time_availability    TEXT,
  project_context      TEXT,
  last_updated         TIMESTAMPTZ DEFAULT NOW()
);

-- One row per daily pipeline run
CREATE TABLE IF NOT EXISTS digest_runs (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  digest_id     TEXT NOT NULL UNIQUE,
  run_date      DATE NOT NULL DEFAULT CURRENT_DATE,
  items_scored  INTEGER,
  items_sent    INTEGER,
  format_used   TEXT,
  status        TEXT DEFAULT 'success',
  error_message TEXT,
  created_at    TIMESTAMPTZ DEFAULT NOW()
);

-- One row per feedback click (Useful / Not Useful)
CREATE TABLE IF NOT EXISTS feedback_events (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  item_id    TEXT NOT NULL,
  digest_id  TEXT NOT NULL,
  item_title TEXT,
  item_url   TEXT,
  value      TEXT NOT NULL CHECK (value IN ('useful', 'not_useful')),
  clicked_at TIMESTAMPTZ DEFAULT NOW()
);

-- Last-run raw items per source (API failure fallback)
CREATE TABLE IF NOT EXISTS raw_items_cache (
  source     TEXT PRIMARY KEY,
  items_json JSONB NOT NULL,
  cached_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Seed the single learning context row (edit these values before running)
INSERT INTO learning_context (
  id,
  learning_goals,
  digest_format,
  learning_methodology,
  skill_levels,
  time_availability,
  project_context
) VALUES (
  1,
  'Build a research agent with web search, summarization, and citation using Claude + MCP. Prioritize production-ready patterns.',
  'top3',
  '{"learning_style": "build_first", "depth_preference": "mixed_with_flags", "consumption_habits": "mixed"}',
  '{"MCP": "beginner", "RAG": "intermediate", "Multi-Agent Systems": "beginner", "Production Deployment": "advanced"}',
  '30 mins/day',
  'Shipping research agent MVP. Need to integrate web search API and build citation workflow.'
)
ON CONFLICT (id) DO NOTHING;

-- New columns added for Streamlit UI (run these if the table already exists)
ALTER TABLE learning_context ADD COLUMN IF NOT EXISTS title TEXT;
ALTER TABLE learning_context ADD COLUMN IF NOT EXISTS skill_level TEXT DEFAULT 'beginner';
ALTER TABLE learning_context ADD COLUMN IF NOT EXISTS depth_preference TEXT DEFAULT 'mixed_with_flags';
ALTER TABLE learning_context ADD COLUMN IF NOT EXISTS delivery_method TEXT DEFAULT 'email';
ALTER TABLE learning_context ADD COLUMN IF NOT EXISTS recipient_email TEXT;
ALTER TABLE learning_context ADD COLUMN IF NOT EXISTS delivery_interval TEXT DEFAULT 'daily';
