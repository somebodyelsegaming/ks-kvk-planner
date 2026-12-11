"""Speedups can be typed the way the game shows them, e.g. 1702 hours."""

import json

from app import database


def test_form_does_not_cap_hours_or_minutes(client, test_event):
    html = client.get(f"/event/{test_event['uid']}").text
    assert 'id="hours-construction"' in html
    assert 'max="23"' not in html
    assert "input.value = 23" not in html
    assert "input.value = 59" not in html


def test_large_speedup_total_is_stored_in_full(client, app, test_event):
    total = 1702 * 60 + 90
    resp = client.post(
        f"/event/{test_event['uid']}/submit",
        data={
            "player_id": "123",
            "player_name": "P1",
            "speedups-training": str(total),
            "slots-training": "[0]",
        },
    )
    assert resp.status_code == 302
    with app.app_context():
        row = database.get_db().execute("SELECT raw_data FROM submissions").fetchone()
        assert json.loads(row[0])["speedups"] == total
