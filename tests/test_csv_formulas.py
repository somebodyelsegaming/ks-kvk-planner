"""Text typed by players must not run as a formula in the exported CSV."""

import csv
import io

import pytest

from app.utils import csv_safe


@pytest.mark.parametrize("name", ["=1+1", "+1", "-1", "@SUM(A1)", " =1"])
def test_formula_text_is_made_plain(name):
    assert csv_safe(name) == "'" + name


@pytest.mark.parametrize("name", ["Alpha", "-", "", "A=B", None])
def test_other_text_is_unchanged(name):
    assert csv_safe(name) == name


def test_export_contains_no_live_formula(client, test_event):
    uid, secret = test_event["uid"], test_event["admin_secret"]
    client.post(
        f"/event/{uid}/submit",
        data={
            "player_id": "123",
            "player_name": '=HYPERLINK("http://x","y")',
            "alliance_name": "=A1",
            "speedups-training": "10",
            "slots-training": "[3]",
        },
    )
    client.post(f"/admin/{uid}/distribute", data={"secret": secret})
    text = client.get(f"/admin/{uid}/export/training?secret={secret}").text
    row = next(r for r in csv.reader(io.StringIO(text)) if r[1] == "123")
    assert row[2] == '\'=HYPERLINK("http://x","y")'
    assert row[5] == "'=A1"
