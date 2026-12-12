"""Per-visitor request limits for the routes anyone can reach.

Counts are kept in memory by each server process, so with several workers the
real ceiling is the limit times the number of workers. That is enough to stop
floods without needing another service.
"""

from flask import request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import Config


def visitor_address() -> str:
    """Return the address to count requests against."""
    if Config.CLIENT_IP_HEADER:
        address = request.headers.get(Config.CLIENT_IP_HEADER, "").strip()
        if address:
            return address
    return get_remote_address()


limiter = Limiter(key_func=visitor_address, storage_uri="memory://")

SUBMIT = "20 per minute; 200 per hour"
CREATE = "5 per minute; 20 per hour"
FEEDBACK = "5 per minute; 30 per hour"
LOOKUP = "15 per minute"
SUPERADMIN = "30 per minute"
