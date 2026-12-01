"""ฉบับไทย: password rule is 6+ characters with at least one digit."""

import pytest

from app.modules.users.schemas import _validate_strong_password


@pytest.mark.parametrize("pw", ["952001", "abc123", "Kg2026", "68108x"])
def test_accepts_six_or_more_with_a_digit(pw: str) -> None:
    assert _validate_strong_password(pw) == pw


@pytest.mark.parametrize(
    "pw",
    [
        "12345",  # too short
        "abcdef",  # no digit
        "123456",  # common
        "111111",  # common
        "12345678",  # common
    ],
)
def test_rejects_short_digitless_or_common(pw: str) -> None:
    with pytest.raises(ValueError):
        _validate_strong_password(pw)
