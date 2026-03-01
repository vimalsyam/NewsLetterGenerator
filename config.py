import os
from dotenv import load_dotenv

load_dotenv()

# --- Apify / Twitter ---
APIFY_API_TOKEN = os.environ["APIFY_API_TOKEN"]
TWITTER_LIST_URL = os.environ["TWITTER_LIST_URL"]
TWITTER_MAX_ITEMS = int(os.getenv("TWITTER_MAX_ITEMS", "50"))

# --- YouTube ---
YOUTUBE_API_KEY = os.environ["YOUTUBE_API_KEY"]
YOUTUBE_CHANNEL_IDS = [
    cid.strip()
    for cid in os.environ["YOUTUBE_CHANNEL_IDS"].split(",")
    if cid.strip()
]
YOUTUBE_MAX_RESULTS = int(os.getenv("YOUTUBE_MAX_RESULTS", "10"))

# --- OpenAI ---
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

# --- Resend ---
RESEND_API_KEY = os.environ["RESEND_API_KEY"]
SENDER_EMAIL = os.environ["SENDER_EMAIL"]
RECIPIENT_EMAIL = os.environ["RECIPIENT_EMAIL"]

# --- Supabase ---
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_SERVICE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

# --- Feedback ---
FEEDBACK_BASE_URL = os.getenv("FEEDBACK_BASE_URL", "http://localhost:8000")
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# --- Pipeline constants ---
TOP_N = int(os.getenv("TOP_N", "15"))
MUST_READ_COUNT = int(os.getenv("MUST_READ_COUNT", "3"))
PRECISION_THRESHOLD = float(os.getenv("PRECISION_THRESHOLD", "0.6"))
PRECISION_WINDOW_DAYS = int(os.getenv("PRECISION_WINDOW_DAYS", "3"))
MIN_SCORE_THRESHOLD = int(os.getenv("MIN_SCORE_THRESHOLD", "4"))
