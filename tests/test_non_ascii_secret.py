"""A secret with accents or other scripts is wrong, not a server error."""


def test_non_ascii_secrets_are_refused(client, test_event):
    assert client.get("/superadmin?secret=é").status_code == 403
    assert client.get(f"/admin/{test_event['uid']}?secret=é").status_code == 403
