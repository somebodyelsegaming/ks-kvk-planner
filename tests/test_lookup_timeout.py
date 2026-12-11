"""MightPulse may take up to 10 seconds to find a player it has never seen."""

from unittest.mock import patch

from app import services


def test_lookup_waits_long_enough_for_a_new_player():
    with patch("app.services.requests.get") as get:
        get.return_value.status_code = 404
        services.fetch_player_info("123")
    assert get.call_args.kwargs["timeout"] > 10
