"""The Referrer-Policy header has to work with Flask-WTF's HTTPS referrer check."""

import re

HOST = "https://planner.example.test"


def _post_create(app, send_referrer):
    """Post the create form over HTTPS with CSRF on, as a real browser would."""
    app.config["WTF_CSRF_ENABLED"] = True
    browser = app.test_client()
    page = browser.get("/", base_url=HOST)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
    return browser.post(
        "/create",
        data={"csrf_token": token, "event_name": "Referrer Check"},
        base_url=HOST,
        headers={"Referer": f"{HOST}/"} if send_referrer else {},
    )


def test_https_form_needs_the_referrer_our_policy_allows(app, client):
    """Without a referrer the form is refused, so the policy must let one through."""
    assert _post_create(app, send_referrer=False).status_code == 400
    assert _post_create(app, send_referrer=True).status_code == 302

    app.config["WTF_CSRF_ENABLED"] = False
    assert client.get("/").headers["Referrer-Policy"] == "same-origin"
