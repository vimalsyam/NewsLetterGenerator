"""FastAPI backend — replaces Vercel serverless functions.

Run with:  uvicorn api.main:app --host 0.0.0.0 --port 8000
"""
import asyncio
import logging
from pathlib import Path

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

logger = logging.getLogger(__name__)

app = FastAPI(title="Learning Digest API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve web_form/ at /form (replaces GitHub Pages)
_WEB_FORM_DIR = Path(__file__).parent.parent / "web_form"
if _WEB_FORM_DIR.exists():
    app.mount("/form", StaticFiles(directory=str(_WEB_FORM_DIR), html=True), name="web_form")


THANK_YOU_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Feedback Received</title>
<style>
  body{font-family:Arial,sans-serif;display:flex;justify-content:center;
       align-items:center;min-height:100vh;margin:0;background:#f5f5f5}
  .card{background:white;padding:40px;border-radius:8px;text-align:center;
        max-width:400px;box-shadow:0 2px 8px rgba(0,0,0,.1)}
  h2{color:#1a1a2e;margin-bottom:8px} p{color:#6b7280} .check{font-size:48px}
</style></head><body>
<div class="card">
  <div class="check">&#10003;</div>
  <h2>Feedback received!</h2>
  <p>Thanks for helping improve your daily digest.</p>
</div></body></html>"""


@app.get("/api/feedback", response_class=HTMLResponse)
async def feedback(
    item_id: str = Query(...),
    digest_id: str = Query(...),
    value: str = Query(...),
    title: str = Query(""),
):
    """Log a Useful / Not Useful click from the digest email."""
    if value not in ("useful", "not_useful"):
        raise HTTPException(400, "value must be 'useful' or 'not_useful'")
    from storage.supabase_client import log_feedback_event
    try:
        log_feedback_event(item_id, digest_id, value, item_title=title)
    except Exception as exc:
        logger.error("Supabase insert error: %s", exc)
        raise HTTPException(500, "Database error")
    return THANK_YOU_HTML


@app.get("/api/get-context")
async def get_context():
    """Return the current learning context row as JSON."""
    from storage.supabase_client import get_learning_context
    return get_learning_context()


class ContextPayload(BaseModel):
    model_config = {"extra": "allow"}


@app.post("/api/update-context")
async def update_context(payload: ContextPayload):
    """Upsert the learning context row with any subset of fields."""
    from storage.supabase_client import update_learning_context
    try:
        update_learning_context(payload.model_dump(exclude_none=True))
    except Exception as exc:
        logger.error("Context update error: %s", exc)
        raise HTTPException(500, str(exc))
    return {"success": True}


@app.post("/api/run-pipeline")
async def run_pipeline():
    """Trigger the full digest pipeline (blocks ~1-3 min until complete)."""
    import pipeline
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, lambda: pipeline.run(force_run=True))
    return {"status": "completed"}
