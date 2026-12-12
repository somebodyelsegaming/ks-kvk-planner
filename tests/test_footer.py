"""Every page says whose version this is and credits the original author."""

from pathlib import Path

import pytest

from config import Config

SE_REPO = "https://github.com/somebodyelsegaming/ks-kvk-planner"
AUTHOR_REPO = "https://github.com/prashmohan/kingdom-appt-planner"
TEMPLATES = Path(__file__).parent.parent / "app" / "templates"


def _has_footer(html):
    return (
        html.count("<footer") == 1
        and "Somebody Else Gaming" in html
        and "by prashmohan" in html
        and SE_REPO in html
        and AUTHOR_REPO in html
    )


@pytest.mark.parametrize(
    "page", [p.name for p in TEMPLATES.glob("*.html") if p.name != "analytics.html"]
)
def test_every_page_template_includes_the_footer(page):
    text = (TEMPLATES / page).read_text(encoding="utf-8")
    assert text.count("partials/_footer.html") == 1
    assert "github.com/" not in text


def test_footer_shows_on_real_pages(client):
    created = client.post("/create", data={"event_name": "Footer"})
    success_url = created.headers["Location"]
    uid = success_url.split("/success/")[1].split("?")[0]
    secret = success_url.split("secret=")[1]
    report = client.post("/api/feedback", json={"title": "a", "description": "b"})
    pages = [
        "/",
        success_url,
        f"/event/{uid}",
        f"/event/{uid}/schedule",
        f"/event/{uid}/finalized",
        f"/admin/{uid}?secret={secret}",
        report.get_json()["report_url"],
    ]
    client.get(f"/superadmin?secret={Config.SUPERADMIN_SECRET}")
    for page in [*pages, "/superadmin"]:
        response = client.get(page, follow_redirects=True)
        assert response.status_code == 200, page
        assert _has_footer(response.get_data(as_text=True)), page
