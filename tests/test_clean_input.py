"""Anyone can post to the player form, so what it stores must be safe to use."""

import json

import pytest

from app import database
from app.utils import clean_slots, clean_text


def _submit(client, uid, slots="[3]", **fields):
    data = {
        "player_id": "123",
        "player_name": "P1",
        "alliance_name": "ABC",
        "speedups-training": "10",
        "slots-training": slots,
        **fields,
    }
    return client.post(f"/event/{uid}/submit", data=data)


def _rows(app):
    with app.app_context():
        return [
            tuple(r)
            for r in database.get_db().execute(
                "SELECT player_name, alliance_name, feasible_slots FROM submissions"
            )
        ]


BAD_SLOTS = ["abc", "5", "[[1]]", '[{"a":1}]', '["1"]', "[null]", "[true]", "[9999,-3]"]


@pytest.mark.parametrize(
    "slots",
    [*BAD_SLOTS, pytest.param("[" * 5000 + "]" * 5000, id="deep")],
)
def test_bad_slot_data_cannot_break_the_admin_page(client, app, test_event, slots):
    _submit(client, test_event["uid"], slots)
    assert _rows(app) == []
    page = client.get(f"/admin/{test_event['uid']}?secret={test_event['admin_secret']}")
    assert page.status_code == 200


def test_rows_already_stored_with_bad_slots_do_not_break_the_admin_page(
    client, app, test_event
):
    _submit(client, test_event["uid"])
    with app.app_context():
        db = database.get_db()
        db.execute("UPDATE submissions SET feasible_slots = '[[1]]'")
        db.commit()
    page = client.get(f"/admin/{test_event['uid']}?secret={test_event['admin_secret']}")
    assert page.status_code == 200


def test_slots_are_stored_sorted_and_unique(client, app, test_event):
    _submit(client, test_event["uid"], '[7, 3, 3, 99, "x"]')
    assert json.loads(_rows(app)[0][2]) == [3, 7]


def test_long_fields_are_cut_and_long_ids_refused(client, app, test_event):
    uid = test_event["uid"]
    _submit(client, uid, player_name="N" * 5000, alliance_name="A" * 5000)
    assert _rows(app)[0][:2] == ("N" * 32, "A" * 9)
    assert _submit(client, uid, player_id="1" * 16).status_code == 400


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("  a \n b\x00\t c ", "a b c"),
        ("ab\u202edc", "abdc"),
        ("T\u15e9\u15f0\u15e9GO \U0001f525", "T\u15e9\u15f0\u15e9GO \U0001f525"),
        ("<b>=1", "<b>=1"),
        (None, ""),
    ],
)
def test_clean_text(raw, expected):
    assert clean_text(raw, 32) == expected


def test_clean_slots_accepts_a_list():
    assert clean_slots([2, 1], 49) == [1, 2]


def test_add_player_follows_the_same_limits(client, app, test_event):
    def add(player_id):
        return client.post(
            f"/admin/{test_event['uid']}/add_player",
            data={
                "secret": test_event["admin_secret"],
                "player_id": player_id,
                "player_name": "N" * 100,
                "alliance_name": "A" * 100,
                "days": "training",
            },
        )

    add("1" * 16)
    assert _rows(app) == []
    add("123")
    assert _rows(app)[0][:2] == ("N" * 32, "A" * 9)
