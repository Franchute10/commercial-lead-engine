"""Reject malformed indexed dates and lookalike platform hosts without network calls."""

import pytest

from lead_engine.application.intent_discovery import _parse_age, _platform
from lead_engine.domain.intent_signal import SignalPlatform


@pytest.mark.parametrize("value", ["999999999999 days ago", "999999999 weeks ago", "999999 days ago"])
def test_relative_date_overflow_remains_unknown(value: str) -> None:
    assert _parse_age(value) is None


@pytest.mark.parametrize(
    "url",
    [
        "https://notreddit.com/request",
        "https://fakenextdoor.com/request",
        "https://notfacebook.com/groups/request",
        "https://reddit.com.example.org/request",
    ],
)
def test_lookalike_hosts_are_public_web(url: str) -> None:
    assert _platform(url) == SignalPlatform.PUBLIC_WEB


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.reddit.com/r/Dallas/request", SignalPlatform.REDDIT),
        ("https://nextdoor.com/p/request", SignalPlatform.NEXTDOOR),
        ("https://www.facebook.com/groups/request", SignalPlatform.FACEBOOK_GROUP),
    ],
)
def test_actual_platform_hosts_keep_classification(url: str, expected: SignalPlatform) -> None:
    assert _platform(url) == expected
