"""Tests for persistent game status loading and atomic saving."""

from pathlib import Path

from activate_agility.core.save import GameStatus, OptionsData, load_game_status, save_game_status


def test_load_missing_file_returns_defaults(tmp_path: Path) -> None:
    status = load_game_status(tmp_path / "missing.json")
    assert status == GameStatus()


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    save_file = tmp_path / "nested" / "gamestatus.json"
    original = GameStatus(
        highscore=42,
        options_data=OptionsData(fullscreen=False, music=True, sound=False),
    )
    save_game_status(original, save_file)
    assert save_file.is_file()
    assert load_game_status(save_file) == original


def test_load_corrupt_json_falls_back_to_defaults(tmp_path: Path) -> None:
    save_file = tmp_path / "gamestatus.json"
    save_file.write_text("{not valid json", encoding="utf-8")
    assert load_game_status(save_file) == GameStatus()


def test_load_clamps_negative_highscore_and_invalid_types(tmp_path: Path) -> None:
    save_file = tmp_path / "gamestatus.json"
    save_file.write_text(
        '{"highscore": -5, "options_data": {"music": "yes", "sound": false}}',
        encoding="utf-8",
    )
    status = load_game_status(save_file)
    assert status.highscore == 0
    assert status.options_data.music is True
    assert status.options_data.sound is False
    assert status.options_data.fullscreen is True
