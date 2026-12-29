"""HUD widgets for the active game scene."""

import time

import pygame

from activate_agility.audio.color_identifier import SpecialColorAudioIdentifier
from activate_agility.core.assets import AssetStore
from activate_agility.ui.font import NumberFont
from activate_agility.utils.sprites import clip_sheet_x, separate_sets_y

GAME_CONFIG_PATH = "images/scenes/game/game.json"
STAT_KEYS = ("health", "mana", "stamina")


class PlayerGauge:
    """Renders health, mana, and stamina icon bars and pip gauges."""

    def __init__(self, assets: AssetStore, max_stats: dict[str, int]) -> None:
        game_data = assets.load_json(GAME_CONFIG_PATH)
        self.positions = game_data["playergauge_position"]

        spriteset = assets.load_image("images/scenes/game/player_gauge.png")
        rows = separate_sets_y(spriteset, (255, 0, 0))
        bar_list, icons, on_gauges, off_gauges = (clip_sheet_x(row) for row in rows)

        self.bar_image = bar_list[0]
        self.icons = icons
        self.gauges: dict[str, list[list[object]]] = {}
        for idx, key in enumerate(STAT_KEYS):
            self.gauges[key] = [
                [True, on_gauges[idx], off_gauges[idx]] for _ in range(max_stats[key])
            ]

    def update(self, stats: dict[str, int]) -> None:
        for key, stat in stats.items():
            for idx, entry in enumerate(self.gauges[key]):
                entry[0] = stat > idx

    def draw(self, display: pygame.Surface) -> None:
        for idx, key in enumerate(STAT_KEYS):
            display.blit(self.icons[idx], self.positions["icon"][key])
            display.blit(self.bar_image, self.positions["bar"][key])

            x, y = self.positions["gauge"][key]
            spacing = self.positions["spacing"][key]
            for is_on, img_on, img_off in self.gauges[key]:
                display.blit(img_on if is_on else img_off, (x, y))  # type: ignore[arg-type]
                x += spacing


class SpecialColorIdentifier:
    """Visual indicator badge announcing the target tile color."""

    def __init__(self, assets: AssetStore, color_index: int) -> None:
        game_data = assets.load_json(GAME_CONFIG_PATH)
        self.indicators = [
            assets.load_image(f"images/scenes/game/special_color_indicator/indicator_{i}.png")
            for i in range(1, 7)
        ]
        self.position = game_data["coloridentifier_position"]
        self.start_of_game = time.perf_counter()
        self.reset(color_index)

    def reset(self, color_index: int) -> None:
        self.special_tile_index = color_index
        self.is_visible = False

    def set_start_time(self, start_of_game: float) -> None:
        self.start_of_game = start_of_game

    def shift_time(self, elapsed: float) -> None:
        """Advance the indicator start time by ``elapsed`` paused seconds."""
        self.start_of_game += elapsed

    def update(self, audio: SpecialColorAudioIdentifier) -> None:
        if not self.is_visible and (time.perf_counter() - self.start_of_game) * 1000 >= 250:
            self.is_visible = True
            audio.play(self.special_tile_index)

    def draw(self, display: pygame.Surface) -> None:
        if self.is_visible:
            display.blit(self.indicators[self.special_tile_index], self.position)


class CounterDisplay:
    """Shared titled numeric HUD counter used for Score and High Score."""

    def __init__(
        self,
        assets: AssetStore,
        font: NumberFont,
        *,
        image_path: str,
        config_key: str,
        initial_value: int = 0,
    ) -> None:
        self.font = font
        self.value = initial_value

        game_data = assets.load_json(GAME_CONFIG_PATH)
        title_img = assets.load_image(image_path)
        wd, ht = title_img.get_size()
        scaled = pygame.transform.scale(title_img, (wd * 2, ht * 2))
        rect = pygame.Rect(game_data[config_key]["title"], scaled.get_size())

        self.title = (scaled, rect)
        self.number_position = game_data[config_key]["numbers"]

    def draw(self, display: pygame.Surface) -> None:
        display.blit(*self.title)
        self.font.render(display, f"{self.value:,}", self.number_position)
