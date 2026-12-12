"""Public routes refuse a flood from one visitor without affecting others."""

import pytest

from app import create_app, database
from app.limits import limiter
from config import Config


@pytest.fixture
def limited(monkeypatch, tmp_path):
    monkeypatch.setattr(Config, "RATELIMIT_ENABLED", True)
    monkeypatch.setattr(Config, "TRUST_PROXY_HEADERS", True)
    monkeypatch.setattr(limiter, "enabled", True)
    monkeypatch.setattr(database, "DATABASE_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr("app.fetch_player_info", lambda fid: None)
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        database.init_db()
    limiter.reset()
    yield app.test_client()
    limiter.reset()


ROUTES = [
    ("/create", {"data": {"event_name": "E"}}, 5),
    ("/event/none/submit", {"data": {}}, 20),
    ("/api/proxy/player", {"json": {"fid": "1"}}, 15),
    ("/api/feedback", {"data": {"title": "a"}}, 5),
]


@pytest.mark.parametrize("url, body, allowed", ROUTES)
def test_flood_is_refused_for_that_visitor_only(limited, url, body, allowed):
    def post(address):
        headers = {"X-Forwarded-For": address}
        return limited.post(url, headers=headers, **body).status_code

    assert 429 not in [post("203.0.113.1") for _ in range(allowed)]
    assert post("203.0.113.1") == 429
    assert post("203.0.113.2") != 429


def test_superadmin_password_guessing_is_limited(limited):
    codes = [limited.get("/superadmin?secret=x").status_code for _ in range(31)]
    assert codes == [403] * 30 + [429]


def test_reading_pages_is_not_limited(limited):
    assert {limited.get("/").status_code for _ in range(60)} == {200}


@pytest.mark.parametrize("header, second_visitor", [("X-Real-IP", 404), ("", 429)])
def test_visitors_are_told_apart_by_the_named_header(
    limited, monkeypatch, header, second_visitor
):
    monkeypatch.setattr(Config, "CLIENT_IP_HEADER", header)

    def post(address):
        headers = {"X-Real-IP": address}
        return limited.post("/event/none/submit", headers=headers).status_code

    assert [post("203.0.113.1") for _ in range(21)][-1] == 429
    assert post("203.0.113.2") == second_visitor
