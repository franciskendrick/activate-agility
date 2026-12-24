"""Tests for game-over session duration formatting."""

from activate_agility.scenes.gameover.status import split_duration


def test_split_duration_zero() -> None:
    assert split_duration(0.0) == {
        "hours": "00:",
        "minutes": "00:",
        "seconds": "00:",
        "milliseconds": "00",
    }


def test_split_duration_preserves_trailing_zero_in_milliseconds() -> None:
    # Regression test: str(round(12.50, 2)).split(".") previously yielded "5" -> "05"
    assert split_duration(12.50) == {
        "hours": "00:",
        "minutes": "00:",
        "seconds": "12:",
        "milliseconds": "50",
    }


def test_split_duration_hours_minutes_seconds() -> None:
    assert split_duration(3665.04) == {
        "hours": "01:",
        "minutes": "01:",
        "seconds": "05:",
        "milliseconds": "04",
    }
