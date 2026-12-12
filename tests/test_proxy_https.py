"""Behind an HTTPS proxy, generated links must be https."""

import pytest

from app import create_app
from config import Config

PROXY = {"X-Forwarded-Proto": "https", "X-Forwarded-For": "203.0.113.9"}


@pytest.mark.parametrize("trusted, scheme", [(True, "https"), (False, "http")])
def test_links_follow_the_proxy_only_when_trusted(monkeypatch, trusted, scheme):
    monkeypatch.setattr(Config, "TRUST_PROXY_HEADERS", trusted)
    page = create_app().test_client().get("/success/abc?secret=s", headers=PROXY).text
    assert f"{scheme}://localhost/event/abc" in page
    assert f"{scheme}://localhost/admin/abc?secret=s" in page
