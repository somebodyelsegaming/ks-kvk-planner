"""The per-day CSV lists every slot as Locked, Tentative or Open."""

import csv
import io


def _export(client, event, day="construction"):
    resp = client.get(
        f"/admin/{event['uid']}/export/{day}?secret={event['admin_secret']}"
    )
    assert resp.status_code == 200
    return list(csv.DictReader(io.StringIO(resp.text)))


def test_every_slot_is_listed_with_its_status(client, test_event):
    uid, secret = test_event["uid"], test_event["admin_secret"]
    for player_id, slot in (("1", 3), ("2", 5)):
        client.post(
            f"/event/{uid}/submit",
            data={
                "player_id": player_id,
                "player_name": f"P{player_id}",
                "alliance_name": f"A{player_id}",
                "speedups-construction": "10",
                "slots-construction": f"[{slot}]",
            },
        )
    client.post(f"/admin/{uid}/distribute", data={"secret": secret})
    client.post(
        f"/admin/{uid}/confirm",
        data={"secret": secret, "slot_index": "3", "day_type": "construction"},
    )

    rows = _export(client, test_event)
    assert list(rows[0])[-2:] == ["Status", "Alliance"]
    assert len(rows) == test_event["slot_count"]
    assert all(r["Event Type"] == "construction" for r in rows)

    taken = {
        i: (r["Player ID"], r["Player Name"], r["Status"], r["Alliance"])
        for i, r in enumerate(rows)
        if r["Status"] != "Open"
    }
    assert taken == {
        3: ("1", "P1", "Locked", "A1"),
        5: ("2", "P2", "Tentative", "A2"),
    }
    assert rows[0]["Player ID"] == rows[0]["Player Name"] == rows[0]["Alliance"] == ""
    assert rows[0]["Appointment Slot"]


def test_empty_day_is_all_open(client, test_event):
    assert {r["Status"] for r in _export(client, test_event, "training")} == {"Open"}


def test_unknown_day_is_not_found(client, test_event):
    resp = client.get(
        f"/admin/{test_event['uid']}/export/bogus?secret={test_event['admin_secret']}"
    )
    assert resp.status_code == 404
