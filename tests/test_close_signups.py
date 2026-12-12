"""Leaders can close the player form without losing their own controls."""

import sqlite3

import pytest

from app import database

CLOSED = "Signups are closed"


@pytest.fixture
def event(test_event):
    return test_event["uid"], test_event["admin_secret"]


def _switch(client, event, value, secret=None):
    uid, real = event
    return client.post(
        f"/admin/{uid}/signups", data={"secret": secret or real, "signups": value}
    )


def _sign_up(client, uid, player_id="123", minutes="100"):
    return client.post(
        f"/event/{uid}/submit",
        data={
            "player_id": player_id,
            "player_name": "P",
            "speedups-training": minutes,
            "slots-training": "[1, 2, 3, 4, 5, 6, 7, 8]",
        },
    )


def _rows(app):
    with app.app_context():
        rows = database.get_db().execute("SELECT player_id, resources FROM submissions")
        return [tuple(row) for row in rows]


def test_closing_stops_new_and_changed_signups(client, app, event):
    uid, _ = event
    assert CLOSED not in client.get(f"/event/{uid}").text
    assert _sign_up(client, uid).status_code == 302
    before = _rows(app)

    assert _switch(client, event, "closed").status_code == 302
    page = client.get(f"/event/{uid}")
    assert page.status_code == 200
    assert CLOSED in page.text
    assert "<form" not in page.text.split(CLOSED, 1)[1]
    for player_id in ("123", "456"):
        refused = _sign_up(client, uid, player_id, "999")
        assert refused.status_code == 403
        assert CLOSED in refused.text
    assert _rows(app) == before

    _switch(client, event, "open")
    assert _sign_up(client, uid, "456").status_code == 302
    assert len(_rows(app)) == 2


def test_leaders_can_still_work_while_closed(client, app, event):
    uid, secret = event
    _sign_up(client, uid)
    _switch(client, event, "closed")
    admin = client.get(f"/admin/{uid}?secret={secret}").text
    assert "Open signups" in admin
    assert "Close signups" not in admin

    auth = {"secret": secret, "day_type": "training"}
    assert client.post(f"/admin/{uid}/distribute", data=auth).status_code == 302
    with app.app_context():
        slot = database.get_db().execute("SELECT slot_index FROM assignments")
        slot = slot.fetchone()[0]
    client.post(f"/admin/{uid}/confirm", data=auth | {"slot_index": slot})
    with app.app_context():
        db = database.get_db()
        assert db.execute("SELECT is_locked FROM assignments").fetchone()[0] == 1
    for page in ("finalized", "schedule"):
        assert client.get(f"/event/{uid}/{page}").status_code == 200


def test_only_that_events_admin_can_switch(client, event):
    uid, _ = event
    assert _switch(client, event, "closed", secret="nope").status_code == 403
    assert _switch(client, event, "sideways").status_code == 400
    assert CLOSED not in client.get(f"/event/{uid}").text


def test_events_from_before_the_switch_stay_open(tmp_path, monkeypatch, app):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.execute(
        "CREATE TABLE events (id INTEGER PRIMARY KEY, uid TEXT, name TEXT, "
        "active_days TEXT, admin_secret TEXT)"
    )
    old.execute("INSERT INTO events (uid) VALUES ('old')")
    old.commit()
    old.close()
    monkeypatch.setattr(database, "DATABASE_PATH", str(path))
    with app.app_context():
        database.init_db()
        row = database.get_db().execute("SELECT signups_open FROM events").fetchone()
    assert row[0] == 1
