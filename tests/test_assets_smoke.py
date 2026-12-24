"""Smoke tests verifying asset integrity, font metrics, and sorted animation loading."""

from activate_agility.audio.color_identifier import COLOR_AUDIO_PATHS
from activate_agility.audio.countdown import COUNTDOWN_AUDIO_PATHS
from activate_agility.audio.music import THEME_MUSIC_PATH
from activate_agility.audio.sound import SFX_PATHS
from activate_agility.core.assets import AssetStore
from activate_agility.core.config import DEFAULT_TEXT_COLOR, STATUS_TEXT_COLOR
from activate_agility.core.timing import frame_multiplier
from activate_agility.scenes.menu.widgets import MenuTiles
from activate_agility.ui.font import NumberFont


def test_all_audio_assets_exist(asset_store: AssetStore) -> None:
    all_paths = [
        THEME_MUSIC_PATH,
        *SFX_PATHS.values(),
        *COUNTDOWN_AUDIO_PATHS.values(),
        *COLOR_AUDIO_PATHS.values(),
    ]
    for rel_path in all_paths:
        assert asset_store.resolve(rel_path).is_file(), f"Missing audio asset: {rel_path}"


def test_all_scene_json_configs_load(asset_store: AssetStore) -> None:
    for rel_path in (
        "images/player/player.json",
        "images/scenes/game/game.json",
        "images/scenes/gameover/gameover.json",
        "images/scenes/menu/menu.json",
        "images/scenes/options/options.json",
        "images/scenes/paused/paused.json",
    ):
        data = asset_store.load_json(rel_path)
        assert isinstance(data, dict) and data


def test_number_font_get_font_rect_uses_color_key(asset_store: AssetStore) -> None:
    font = NumberFont(asset_store)
    rect_default = font.get_font_rect("12:34", (10, 20), enlarge=2, color=DEFAULT_TEXT_COLOR)
    rect_status = font.get_font_rect("99,000", (0, 0), enlarge=1, color=STATUS_TEXT_COLOR)
    assert rect_default.width > 0 and rect_default.height > 0
    assert rect_status.width > 0 and rect_status.height > 0


def test_menu_tiles_load_all_four_sorted_animations(asset_store: AssetStore) -> None:
    tiles = MenuTiles(asset_store)
    assert len(tiles.animations) == 4
    assert [len(anim) for anim in tiles.animations] == [100, 114, 65, 65]


def test_frame_multiplier_never_zero() -> None:
    assert frame_multiplier(0.0, 3) == 3
    assert frame_multiplier(1.0, 5) == 5
    assert frame_multiplier(100.0, 3) == 3
