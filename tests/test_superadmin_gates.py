"""The superadmin can close event creation and pause signups while running."""

import pytest

from app import database
from config import Config

SIGNUPS_CLOSED = "Signups are closed"
CREATION_CLOSED = "Creating new events is turned off"


@pytest.fixture
def boss(app):
    client = app.test_client()
    with client.session_transaction() as session:
        session["is_superadmin"] = True
    return client


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(Config, "CREATE_EVENT_KEY", "sesame")


def _gate(client, name, value):
    return client.post(f"/superadmin/gates/{name}", data={"value": value}).status_code


def _create(client, key=""):
    form = {"event_name": "New", "create_key": key}
    return client.post("/create", data=form).status_code


def _sign_up(client, uid):
    return client.post(
        f"/event/{uid}/submit",
        data={
            "player_id": "123",
            "player_name": "P",
            "speedups-training": "100",
            "slots-training": "[1, 2, 3, 4, 5, 6, 7, 8]",
        },
    ).status_code


def _count(app, table):
    with app.app_context():
        db = database.get_db()
        return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_each_creation_setting(client, boss, app, key):
    assert (_create(client), _create(client, "sesame")) == (403, 302)

    assert _gate(boss, "event_creation", "closed") == 302
    page = client.get("/").text
    assert CREATION_CLOSED in page
    assert 'action="/create"' not in page
    assert (_create(client), _create(client, "sesame")) == (403, 403)
    assert _count(app, "events") == 1

    _gate(boss, "event_creation", "open")
    assert 'name="create_key"' not in client.get("/").text
    assert _create(client) == 302

    _gate(boss, "event_creation", "passphrase")
    assert 'name="create_key"' in client.get("/").text
    assert (_create(client), _create(client, "sesame")) == (403, 302)


def test_losing_the_passphrase_never_opens_creation(client, boss, key, monkeypatch):
    _gate(boss, "event_creation", "passphrase")
    monkeypatch.setattr(Config, "CREATE_EVENT_KEY", "")
    assert _create(client) == 403
    assert CREATION_CLOSED in client.get("/").text
    assert _gate(boss, "event_creation", "passphrase") == 400


def test_pause_covers_every_event_and_leaves_the_rest_working(
    client, boss, app, test_event
):
    uid, secret = test_event["uid"], test_event["admin_secret"]
    assert _sign_up(client, uid) == 302
    assert _gate(boss, "all_signups", "paused") == 302

    assert SIGNUPS_CLOSED in client.get(f"/event/{uid}").text
    assert _sign_up(client, uid) == 403
    admin = f"/admin/{uid}?secret={secret}"
    assert "paused on the whole site" in client.get(admin).text
    assigned = client.post(f"/admin/{uid}/distribute", data={"secret": secret})
    assert assigned.status_code == 302
    assert _count(app, "assignments") == 1
    assert client.get(f"/event/{uid}/finalized").status_code == 200
    assert _create(client) == 302

    _gate(boss, "all_signups", "open")
    assert _sign_up(client, uid) == 302
    assert "paused on the whole site" not in client.get(admin).text


def test_ending_a_pause_keeps_closed_events_closed(client, boss, test_event):
    uid = test_event["uid"]
    assert (
        boss.post(
            f"/superadmin/events/{uid}/signups", data={"value": "closed"}
        ).status_code
        == 302
    )
    _gate(boss, "all_signups", "paused")
    _gate(boss, "all_signups", "open")
    assert _sign_up(client, uid) == 403
    boss.post(f"/superadmin/events/{uid}/signups", data={"value": "open"})
    assert _sign_up(client, uid) == 302


def test_dashboard_shows_the_switches(boss, test_event):
    page = boss.get("/superadmin").text
    assert "Who can create events" in page
    assert "Signups on every event" in page
    assert "Signups open" in page


def test_only_the_superadmin_can_flip_them(client, boss, app, test_event):
    uid, secret = test_event["uid"], test_event["admin_secret"]
    for path in ("gates/all_signups", "gates/event_creation", f"events/{uid}/signups"):
        data = {"value": "closed", "secret": secret}
        assert client.post(f"/superadmin/{path}", data=data).status_code == 403
    assert _count(app, "settings") == 0
    assert _gate(boss, "all_signups", "sideways") == 400
    assert _gate(boss, "nonsense", "open") == 400
    missing = boss.post("/superadmin/events/nope/signups", data={"value": "open"})
    assert missing.status_code == 404
