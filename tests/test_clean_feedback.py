"""Anyone can send a report, so its text gets the same cleaning as player names."""

import pytest

from app import database
from app.utils import clean_multiline_text


def _stored(app, sql):
    with app.app_context():
        return [tuple(r) for r in database.get_db().execute(sql)]


def test_multiline_keeps_line_breaks_and_drops_hidden_characters():
    raw = "Step 1\r\nStep\u202e 2\x00\n\nالعربية 🐛"
    assert clean_multiline_text(raw, 100) == "Step 1\nStep 2\n\nالعربية 🐛"
    assert clean_multiline_text(None, 100) == ""
    assert clean_multiline_text("x" * 50, 10) == "x" * 10


@pytest.mark.parametrize("payload", [[1, 2], "text", 5, True])
def test_report_that_is_not_an_object_is_refused(app, client, payload):
    assert client.post("/api/feedback", json=payload).status_code == 400
    assert _stored(app, "SELECT COUNT(*) FROM translation_reports") == [(0,)]


def test_hidden_characters_are_not_stored(app, client):
    response = client.post(
        "/api/feedback",
        json={
            "report_type": "bug",
            "title": "evil\u202etxt\x1b",
            "description": "one\ntwo\x00",
            "context_notes": "n\u2066ote",
            "page_url": "https://a.test/\u202e",
        },
    )
    assert response.status_code == 201
    assert _stored(
        app,
        "SELECT original_text, suggested_text, context_notes, page_url"
        " FROM translation_reports",
    ) == [("eviltxt", "one\ntwo", "note", "https://a.test/")]

    reply = client.post(
        response.get_json()["report_url"] + "/comment", data={"message": "a\u202eb\nc"}
    )
    assert reply.status_code == 302
    assert _stored(app, "SELECT message FROM report_comments") == [("ab\nc",)]


def test_report_of_only_hidden_characters_is_refused(client):
    response = client.post(
        "/api/feedback", json={"title": "\u202e\x00", "description": "x"}
    )
    assert response.status_code == 400
