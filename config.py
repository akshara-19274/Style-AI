import os
from dotenv import load_dotenv

# Load variables from .env file (if present) — does nothing in production
# where environment variables are set directly.
load_dotenv()

# ── Flask ──────────────────────────────────────────────────────────────────────
SECRET_KEY = os.environ.get("SECRET_KEY", "outfit_reco_secret_2024")

# ── HuggingFace tokens (Virtual Try-On via IDM-VTON) ──────────────────────────
HF_TOKENS = [
    t for t in [
        os.environ.get("HF_TOKEN_1", ""),
        os.environ.get("HF_TOKEN_2", ""),
    ] if t.strip()
]
HF_TOKEN = HF_TOKENS[0] if HF_TOKENS else ""

# ── Firebase Admin SDK ─────────────────────────────────────────────────────────
# Path to the service account JSON you downloaded from:
# Firebase Console → Project Settings → Service Accounts → Generate new private key
FIREBASE_CREDENTIALS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "firebase_credentials.json"
)

# ── Firebase Web App Config ────────────────────────────────────────────────────
# Get these values from:
# Firebase Console → Project Settings → General → Your Apps → Web App → Config
#
FIREBASE_API_KEY             = os.environ.get("FIREBASE_API_KEY", "")
FIREBASE_AUTH_DOMAIN         = os.environ.get("FIREBASE_AUTH_DOMAIN", "")
FIREBASE_PROJECT_ID          = os.environ.get("FIREBASE_PROJECT_ID", "")
FIREBASE_STORAGE_BUCKET      = os.environ.get("FIREBASE_STORAGE_BUCKET", "")
FIREBASE_MESSAGING_SENDER_ID = os.environ.get("FIREBASE_MESSAGING_SENDER_ID", "")
FIREBASE_APP_ID              = os.environ.get("FIREBASE_APP_ID", "")
