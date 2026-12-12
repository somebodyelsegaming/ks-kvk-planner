import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-key-for-internal-use-only-123")
    SUPERADMIN_SECRET = os.environ.get(
        "SUPERADMIN_SECRET", "dev-superadmin-secret-change-me"
    )
    # Passphrase needed to create an event. Blank leaves creation open to anyone.
    CREATE_EVENT_KEY = os.environ.get("CREATE_EVENT_KEY", "")
    # Set to true only when a reverse proxy (Railway, Nginx, Caddy) sits in front.
    # Without one, visitors could fake their address with these headers.
    TRUST_PROXY_HEADERS = (
        os.environ.get("TRUST_PROXY_HEADERS", "false").lower() == "true"
    )
    # Per-visitor limits on public routes. Behind a proxy, also set
    # TRUST_PROXY_HEADERS, or every visitor shares one limit.
    # Some hosts send the visitor's address in their own header (Railway uses
    # X-Real-IP). Name it only if the host always sets it, since visitors could
    # fake it otherwise.
    CLIENT_IP_HEADER = os.environ.get("CLIENT_IP_HEADER", "")
    RATELIMIT_ENABLED = os.environ.get("RATELIMIT_ENABLED", "true").lower() == "true"
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "data/planner.db")
    ENABLE_SCREENSHOT_UPLOAD = (
        os.environ.get("ENABLE_SCREENSHOT_UPLOAD", "false").lower() == "true"
    )
    # Fewest time slots a player must pick for each day they sign up for
    MIN_SLOTS_PER_DAY = max(1, min(int(os.environ.get("MIN_SLOTS_PER_DAY", "1")), 48))
    GA_MEASUREMENT_ID = os.environ.get("GA_MEASUREMENT_ID")
    EXTERNAL_API_SECRET = os.environ.get("EXTERNAL_API_SECRET")
    MIGHTPULSE_API_KEY = os.environ.get("MIGHTPULSE_API_KEY")
    MIGHTPULSE_BASE_URL = os.environ.get(
        "MIGHTPULSE_BASE_URL", "https://api.mightpulse.com/v1"
    )
    MAX_SCREENSHOT_COUNT = 5
    MAX_SCREENSHOT_FILE_SIZE = 5 * 1024 * 1024  # 5MB per screenshot
    MAX_CONTENT_LENGTH = (
        20 * 1024 * 1024
    )  # 20MB total upload limit for multi-screenshots

    # Session cookie security defaults
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )
