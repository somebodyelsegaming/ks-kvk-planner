"""Admins can add a player who never filled in the form."""

import json

import pytest

from app import database


@pytest.fixture
def add(client, test_event):
    def _add(**overrides):
        data = {
            "secret": test_event["admin_secret"],
            "player_id": "123",
            "player_name": "Whale",
            "alliance_name": "AAA",
            "days": ["construction"],
        }
        data.update(overrides)
        return client.post(
            f"/admin/{test_event['uid']}/add_player", data=data, follow_redirects=True
        )

    return _add


def _rows(app, sql):
    with app.app_context():
        return [tuple(r) for r in database.get_db().execute(sql).fetchall()]


def test_adds_one_empty_record_per_selected_day(app, add):
    resp = add(days=["construction", "research"])
    assert "Saved Whale" in resp.text
    rows = _rows(
        app,
        "SELECT day_type, player_id, player_name, alliance_name, resources, feasible_slots, raw_data FROM submissions ORDER BY day_type",
    )
    assert [r[:6] for r in rows] == [
        ("construction", "123", "Whale", "AAA", 0, "[]"),
        ("research", "123", "Whale", "AAA", 0, "[]"),
    ]
    assert json.loads(rows[1][6]) == {"speedups": 0, "truegold_dust": 0}


def test_blank_alliance_is_stored_as_a_hyphen(app, add):
    add(alliance_name="")
    assert _rows(app, "SELECT alliance_name FROM submissions") == [("-",)]


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"player_id": "12a"}, "Player ID must be numeric"),
        ({"player_id": ""}, "Player ID must be numeric"),
        ({"player_name": " "}, "valid Player Name"),
        ({"days": []}, "at least one day"),
        ({"days": ["bogus"]}, "at least one day"),
    ],
)
def test_incomplete_entries_are_refused(app, add, overrides, message):
    assert message in add(**overrides).text
    assert _rows(app, "SELECT id FROM submissions") == []


def test_requires_the_admin_secret(app, add):
    assert add(secret="wrong").status_code == 403
    assert _rows(app, "SELECT id FROM submissions") == []


def test_never_overwrites_what_a_player_submitted(client, app, add, test_event):
    uid, secret = test_event["uid"], test_event["admin_secret"]
    client.post(
        f"/event/{uid}/submit",
        data={
            "player_id": "123",
            "player_name": "Old",
            "alliance_name": "BBB",
            "speedups-construction": "50",
            "slots-construction": "[3]",
        },
    )
    client.post(
        f"/admin/{uid}/manual_assign",
        data={
            "secret": secret,
            "submission_id": f"{uid}_123_construction",
            "slot_index": "3",
        },
    )
    columns = "SELECT resources, raw_data, feasible_slots, status FROM submissions"
    before = _rows(app, columns)
    add(alliance_name="")
    assert _rows(app, columns) == before
    assert _rows(app, "SELECT player_name, alliance_name FROM submissions") == [
        ("Whale", "BBB")
    ]
    assert _rows(app, "SELECT slot_index, is_locked FROM assignments") == [(3, 1)]


def test_is_waitlisted_until_placed_by_hand(client, app, add, test_event):
    uid, secret = test_event["uid"], test_event["admin_secret"]
    add()
    client.post(f"/admin/{uid}/distribute", data={"secret": secret})
    assert _rows(app, "SELECT status FROM submissions") == [("Waitlisted",)]
    assert _rows(app, "SELECT * FROM assignments") == []

    client.post(
        f"/admin/{uid}/manual_assign",
        data={
            "secret": secret,
            "submission_id": f"{uid}_123_construction",
            "slot_index": "7",
        },
    )
    assert _rows(app, "SELECT slot_index, is_locked FROM assignments") == [(7, 1)]
    assert "Whale" in client.get(f"/event/{uid}/finalized").text


def test_avatar_from_the_lookup_is_stored_only_if_safe(app, add):
    add(avatar_url="https://example.test/a.png")
    add(avatar_url="")
    assert _rows(app, "SELECT avatar_url FROM submissions") == [
        ("https://example.test/a.png",)
    ]
    add(player_id="456", avatar_url="javascript:alert(1)")
    assert _rows(app, "SELECT avatar_url FROM submissions WHERE player_id = '456'") == [
        (None,)
    ]
