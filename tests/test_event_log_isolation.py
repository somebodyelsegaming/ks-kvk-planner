"""An event's log page shows only that event's entries."""

import json
import os

import pytest

from app import database

LINES = [
    "t - INFO - SUBMISSION: Player A (1) submitted resources for event other1\n",
    "t - INFO - ADMIN: Automatic distribution triggered for event kvk, day all\n",
    "t - INFO - ADMIN: Lock - Slot 3 for day training in event kvk\n",
    "t - INFO - ADMIN: Lock - Slot 4 for day training in event kvk-2\n",
]


@pytest.fixture
def logs(client, app, tmp_path, monkeypatch):
    (tmp_path / "logs").mkdir()
    (tmp_path / "app").mkdir()
    (tmp_path / "logs" / "audit.log").write_text("".join(LINES))
    monkeypatch.setattr(app, "root_path", os.path.join(tmp_path, "app"))

    def read(uid):
        with app.app_context():
            db = database.get_db()
            db.execute(
                "INSERT INTO events (uid, name, active_days, admin_secret) VALUES (?, ?, ?, ?)",
                (uid, "E", json.dumps({"training": True}), "s"),
            )
            db.commit()
        return client.get(f"/admin/{uid}/logs?secret=s").text

    return read


@pytest.mark.parametrize("uid", ["SUBMISSION", "INFO", "Player", "day", "event"])
def test_common_words_as_event_codes_reveal_nothing(logs, uid):
    assert logs(uid) == ""


def test_an_event_sees_its_own_entries_only(logs):
    assert logs("kvk") == LINES[1] + LINES[2]
