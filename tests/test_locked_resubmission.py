"""Submitting again must not undo an appointment leadership has locked."""

import pytest

from app import database


def _submit(client, uid, name="P1", **days):
    data = {"player_id": "123", "player_name": name, "alliance_name": name}
    for day, slots in days.items():
        data[f"speedups-{day}"] = "10"
        data[f"slots-{day}"] = slots
    return client.post(f"/event/{uid}/submit", data=data, follow_redirects=True)


def _rows(app, sql):
    with app.app_context():
        return [tuple(r) for r in database.get_db().execute(sql).fetchall()]


SUBMISSIONS = "SELECT day_type, player_name, alliance_name, feasible_slots, status FROM submissions ORDER BY day_type"
ASSIGNMENTS = (
    "SELECT day_type, slot_index, is_locked FROM assignments ORDER BY day_type"
)


@pytest.fixture
def locked(client, test_event):
    """A player with construction locked into slot 3."""
    uid = test_event["uid"]
    _submit(client, uid, construction="[3]")
    client.post(
        f"/admin/{uid}/manual_assign",
        data={
            "secret": test_event["admin_secret"],
            "submission_id": f"{uid}_123_construction",
            "slot_index": "3",
        },
    )
    return uid


def test_resubmitting_a_locked_day_changes_nothing(client, app, locked):
    before = _rows(app, SUBMISSIONS), _rows(app, ASSIGNMENTS)
    resp = _submit(client, locked, name="Stranger", construction="[8]")
    assert (_rows(app, SUBMISSIONS), _rows(app, ASSIGNMENTS)) == before
    assert "already locked" in resp.text


def test_other_days_still_update(client, app, locked):
    resp = _submit(client, locked, construction="[8]", training="[5]")
    assert _rows(app, ASSIGNMENTS) == [("construction", 3, 1)]
    assert [(r[0], r[3]) for r in _rows(app, SUBMISSIONS)] == [
        ("construction", "[3]"),
        ("training", "[5]"),
    ]
    assert "already locked" in resp.text


def test_adding_another_day_shows_no_locked_notice(client, locked):
    assert "already locked" not in _submit(client, locked, training="[5]").text


def test_notice_is_shown_once(client, locked):
    _submit(client, locked, construction="[8]")
    assert "already locked" not in client.get("/submission-success").text


def test_unlocked_day_can_be_resubmitted(client, app, locked, test_event):
    client.post(
        f"/admin/{locked}/unlock",
        data={
            "secret": test_event["admin_secret"],
            "slot_index": "3",
            "day_type": "construction",
        },
    )
    _submit(client, locked, construction="[8]")
    assert _rows(app, ASSIGNMENTS) == []
    assert _rows(app, SUBMISSIONS)[0][3] == "[8]"
