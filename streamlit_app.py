"""Streamlit UI — Daily Learning Digest Setup.

Run with:  streamlit run streamlit_app.py
"""
import io
import logging
import os
from datetime import date, timedelta

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Daily Learning Digest — Setup",
    page_icon="📚",
    layout="centered",
)

# ---------- helpers ----------

def _load_context() -> dict:
    """Load current learning context from the FastAPI backend. Returns {} on failure."""
    try:
        import requests
        import config
        resp = requests.get(f"{config.API_BASE_URL}/api/get-context", timeout=10)
        return resp.json() if resp.ok else {}
    except Exception as e:
        st.warning(f"Could not load saved settings: {e}")
        return {}


def _save_context(payload: dict) -> bool:
    """Upsert learning_context via FastAPI. Returns True on success."""
    try:
        import requests
        import config
        resp = requests.post(
            f"{config.API_BASE_URL}/api/update-context",
            json=payload,
            timeout=10,
        )
        resp.raise_for_status()
        return True
    except Exception as e:
        st.error(f"Failed to save settings: {e}")
        return False


def _capture_logs() -> io.StringIO:
    """Attach a StringIO log handler to the root logger and return the buffer.
    Logs written during the pipeline run will be captured there."""
    buf = io.StringIO()
    handler = logging.StreamHandler(buf)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s — %(message)s"))
    logging.getLogger().addHandler(handler)
    return buf


def _next_run_label(delivery_interval: str) -> str:
    today = date.today()
    if delivery_interval == "weekly":
        # next Monday
        days_ahead = (7 - today.weekday()) % 7 or 7
        next_run = today + timedelta(days=days_ahead)
        return f"Next digest: **Monday {next_run.strftime('%B %d, %Y')}** at 6:00 AM UTC"
    return f"Next digest: **tomorrow {(today + timedelta(days=1)).strftime('%B %d, %Y')}** at 6:00 AM UTC"


# ---------- UI ----------

st.title("📚 Daily Learning Digest")
st.caption("Configure what you want to learn and how you want it delivered.")

# Load existing context once per session
if "ctx" not in st.session_state:
    st.session_state.ctx = _load_context()

ctx: dict = st.session_state.ctx
methodology = ctx.get("learning_methodology") or {}

# ---- derive current values (with defaults) ----
cur_title           = ctx.get("title", "")
cur_goals           = ctx.get("learning_goals", "")
cur_skill           = (ctx.get("skill_level") or "beginner").capitalize()
cur_time            = (ctx.get("time_availability") or "daily").capitalize()
cur_project         = ctx.get("project_context", "")
raw_depth           = ctx.get("depth_preference") or methodology.get("depth_preference", "quick_wins")
cur_depth           = "Deep" if raw_depth == "deep_dives" else "Preliminary"
cur_method          = (ctx.get("delivery_method") or "email").capitalize()
cur_email           = ctx.get("recipient_email") or os.getenv("RECIPIENT_EMAIL", "")
cur_interval        = (ctx.get("delivery_interval") or "daily").capitalize()

# ---- form ----
with st.form("setup_form"):

    # Section 1 — Topic
    st.subheader("📌 Topic")
    title = st.text_input(
        "Topic Title",
        value=cur_title,
        placeholder="e.g. MCP Basics, Production RAG, Multi-Agent Systems",
        help="A short name for this learning focus.",
    )
    learning_goals = st.text_area(
        "What are you trying to learn?",
        value=cur_goals,
        height=100,
        placeholder="e.g. Build a research agent with web search and citation using Claude + MCP. "
                    "Prioritize production-ready patterns.",
    )

    st.divider()

    # Section 2 — Level
    st.subheader("🎓 Your Current Level")
    skill_level = st.radio(
        "How would you describe your current knowledge on this topic?",
        options=["Beginner", "Intermediate", "Advanced"],
        index=["Beginner", "Intermediate", "Advanced"].index(cur_skill)
              if cur_skill in ["Beginner", "Intermediate", "Advanced"] else 0,
        horizontal=True,
    )

    st.divider()

    # Section 3 — Time
    st.subheader("⏱ Consumption Time")
    time_availability = st.radio(
        "How often do you want to receive and consume the digest?",
        options=["Daily", "Weekly"],
        index=0 if cur_time == "Daily" else 1,
        horizontal=True,
    )

    st.divider()

    # Section 4 — Context & Depth
    st.subheader("🔍 Context & Research Depth")
    project_context = st.text_area(
        "Your context",
        value=cur_project,
        height=100,
        placeholder="e.g. Building a Python + Node.js app. Need to integrate a vector DB "
                    "and deploy to GCP by end of month.",
        help="What are you currently building or working on? The more specific, the better the curation.",
    )
    depth_preference = st.radio(
        "How deep should the research go?",
        options=["Preliminary", "Deep"],
        index=0 if cur_depth == "Preliminary" else 1,
        horizontal=True,
        help="Preliminary: quick wins, summaries, actionable tips. "
             "Deep: papers, detailed tutorials, first-principles explanations.",
    )

    st.divider()

    # Section 5 — Delivery
    st.subheader("📬 How to Deliver Results")
    delivery_method = st.selectbox(
        "Output method",
        options=["Email"],
        index=0,
        help="More delivery methods (Slack, Notion) coming in future versions.",
    )

    recipient_email = ""
    delivery_interval = "Daily"
    if delivery_method == "Email":
        recipient_email = st.text_input(
            "Your email address",
            value=cur_email,
            placeholder="you@example.com",
        )
        delivery_interval = st.radio(
            "Send interval",
            options=["Daily", "Weekly"],
            index=0 if cur_interval == "Daily" else 1,
            horizontal=True,
            help="Daily: every morning at 6 AM UTC. Weekly: every Monday at 6 AM UTC.",
        )

    st.divider()

    submitted = st.form_submit_button("💾 Save & Activate", use_container_width=True, type="primary")

# ---- on submit ----
if submitted:
    if not title.strip():
        st.error("Please enter a Topic Title.")
    elif not learning_goals.strip():
        st.error("Please describe what you want to learn.")
    elif delivery_method == "Email" and not recipient_email.strip():
        st.error("Please enter your email address.")
    else:
        payload = {
            "title": title.strip(),
            "learning_goals": learning_goals.strip(),
            "skill_level": skill_level.lower(),
            "time_availability": time_availability.lower(),
            "project_context": project_context.strip(),
            "depth_preference": "deep_dives" if depth_preference == "Deep" else "quick_wins",
            "delivery_method": delivery_method.lower(),
            "recipient_email": recipient_email.strip() if delivery_method == "Email" else None,
            "delivery_interval": delivery_interval.lower() if delivery_method == "Email" else "daily",
            # keep learning_methodology in sync for backward compatibility
            "learning_methodology": {
                **(ctx.get("learning_methodology") or {}),
                "depth_preference": "deep_dives" if depth_preference == "Deep" else "quick_wins",
            },
        }

        if _save_context(payload):
            # update session cache
            st.session_state.ctx.update(payload)
            st.success(
                f"✅ Settings saved!  \n"
                f"{_next_run_label(delivery_interval.lower())}"
            )

# ---- instant newsletter ----
st.divider()
st.subheader("🧪 Test Your Setup")
st.caption("Send a newsletter right now using your current saved settings.")

if st.button("🚀 Get Instant Newsletter", type="primary", use_container_width=True):
    email_to = (st.session_state.ctx.get("recipient_email") or os.getenv("RECIPIENT_EMAIL", "")).strip()
    if not email_to:
        st.error("No email address configured. Fill in your email above and click **Save & Activate** first.")
    else:
        log_buffer = _capture_logs()
        with st.spinner("Running pipeline — ingesting, scoring, and sending email… (1–3 min)"):
            try:
                import requests
                import config
                resp = requests.post(
                    f"{config.API_BASE_URL}/api/run-pipeline",
                    timeout=300,
                )
                resp.raise_for_status()
                st.success(f"✅ Newsletter sent to **{email_to}**!")
            except Exception as exc:
                st.error(f"Pipeline failed: {exc}")
        with st.expander("Pipeline logs", expanded=False):
            st.code(log_buffer.getvalue() or "(no log output captured)", language="text")

# ---- current settings sidebar ----
with st.sidebar:
    st.header("Current Settings")
    if ctx:
        st.write(f"**Topic:** {ctx.get('title') or '—'}")
        st.write(f"**Level:** {(ctx.get('skill_level') or '—').capitalize()}")
        st.write(f"**Interval:** {(ctx.get('delivery_interval') or '—').capitalize()}")
        st.write(f"**Email:** {ctx.get('recipient_email') or os.getenv('RECIPIENT_EMAIL', '—')}")
        if ctx.get("last_updated"):
            st.caption(f"Last updated: {ctx['last_updated'][:10]}")
    else:
        st.info("No settings saved yet.")
