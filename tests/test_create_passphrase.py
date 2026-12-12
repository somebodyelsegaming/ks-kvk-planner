"""Hosts can require a passphrase to create events."""

import pytest

from app import database
from config import Config

FORM = {
    "event_name": "KvK 10",
    "construction_day": "3",
    "research_day": "5",
    "training_day": "2",
    "slot_count": "48",
}


def _events(app):
    with app.app_context():
        return database.get_db().execute("SELECT COUNT(*) FROM events").fetchone()[0]


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(Config, "CREATE_EVENT_KEY", "open sésame")


def test_creation_stays_open_without_a_key(client, app):
    assert 'name="create_key"' not in client.get("/").text
    assert client.post("/create", data=FORM).status_code == 302
    assert _events(app) == 1


@pytest.mark.parametrize("extra", [{}, {"create_key": ""}, {"create_key": "nopé"}])
def test_wrong_or_missing_passphrase_creates_nothing(client, app, key, extra):
    page = client.post("/create", data=FORM | extra)
    assert page.status_code == 403
    assert "That passphrase is not correct." in page.text
    assert _events(app) == 0


def test_what_was_typed_is_kept_except_the_passphrase(client, key):
    page = client.post("/create", data=FORM | {"create_key": "wrong-guess"}).text
    assert 'value="KvK 10"' in page
    assert "wrong-guess" not in page
    checked = [line for line in page.splitlines() if "checked>" in line]
    picks = [
        f'name="{name}" value="{value}"'
        for name, value in FORM.items()
        if name != "event_name"
    ]
    assert len(checked) == 4
    assert all(any(pick in line for line in checked) for pick in picks)


def test_right_passphrase_creates_the_event(client, app, key):
    assert 'name="create_key"' in client.get("/").text
    sent = client.post("/create", data=FORM | {"create_key": " open sésame "})
    assert sent.status_code == 302
    assert _events(app) == 1
