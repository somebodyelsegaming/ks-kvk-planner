"""Site-wide switches the superadmin can flip while the site is running."""

import sqlite3

from config import Config

EVENT_CREATION = "event_creation"
ALL_SIGNUPS = "all_signups"

CHOICES = {
    EVENT_CREATION: ("open", "passphrase", "closed"),
    ALL_SIGNUPS: ("open", "paused"),
}


def _stored(db: sqlite3.Connection, name: str) -> str | None:
    row = db.execute("SELECT value FROM settings WHERE name = ?", (name,)).fetchone()
    return row[0] if row else None


def event_creation(db: sqlite3.Connection) -> str:
    """Return who can create events: open, passphrase or closed.

    Until the superadmin picks one, having a passphrase set decides it. If
    passphrase was picked but none is set any more, creation is closed rather
    than open to everyone.
    """
    mode = _stored(db, EVENT_CREATION)
    if mode is None:
        return "passphrase" if Config.CREATE_EVENT_KEY.strip() else "open"
    if mode == "passphrase" and not Config.CREATE_EVENT_KEY.strip():
        return "closed"
    return mode


def all_signups(db: sqlite3.Connection) -> str:
    """Return whether signups are paused on every event: open or paused."""
    return _stored(db, ALL_SIGNUPS) or "open"


def set_gate(db: sqlite3.Connection, name: str, value: str) -> None:
    db.execute(
        "INSERT INTO settings (name, value) VALUES (?, ?) "
        "ON CONFLICT (name) DO UPDATE SET value = excluded.value",
        (name, value),
    )
    db.commit()
