"""Each day a player signs up for needs enough time slots to be placed."""

import pytest

from app import database
from config import Config


def _submit(client, uid, **days):
    data = {"player_id": "123", "player_name": "P1", "alliance_name": "ABC"}
    for day, slots in days.items():
        data[f"speedups-{day}"] = "10"
        data[f"slots-{day}"] = slots
    return client.post(f"/event/{uid}/submit", data=data)


def _stored(app):
    with app.app_context():
        rows = database.get_db().execute("SELECT day_type FROM submissions")
        return sorted(r[0] for r in rows)


@pytest.fixture
def six(monkeypatch):
    monkeypatch.setattr(Config, "MIN_SLOTS_PER_DAY", 6)


def test_default_still_accepts_one_slot(client, app, test_event):
    assert _submit(client, test_event["uid"], training="[3]").status_code == 302
    assert _stored(app) == ["training"]


def test_resources_without_any_slot_are_refused(client, app, test_event):
    assert _submit(client, test_event["uid"], training="[]").status_code == 400
    assert _stored(app) == []


def test_five_slots_are_refused_and_six_accepted(client, app, test_event, six):
    uid = test_event["uid"]
    refused = _submit(client, uid, training="[1,2,3,4,5]")
    assert refused.status_code == 400
    assert "at least 6" in refused.text
    assert _submit(client, uid, training="[1,2,3,4,5,6]").status_code == 302
    assert _stored(app) == ["training"]


def test_repeated_slots_count_once(client, app, test_event, six):
    refused = _submit(client, test_event["uid"], training="[1,1,1,1,1,1]")
    assert refused.status_code == 400


def test_one_short_day_stores_nothing(client, app, test_event, six):
    refused = _submit(
        client, test_event["uid"], construction="[1,2,3,4,5,6]", research="[1]"
    )
    assert refused.status_code == 400
    assert _stored(app) == []


def test_form_shows_the_minimum_only_when_there_is_one(client, test_event, monkeypatch):
    url = f"/event/{test_event['uid']}"
    assert 'id="slot-count-training"' not in client.get(url).text
    monkeypatch.setattr(Config, "MIN_SLOTS_PER_DAY", 6)
    page = client.get(url).text
    assert "Pick at least 6 time slots. Each day has 49 spots." in page
