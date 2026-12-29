"""Game scene countdown widget."""

import time

import pygame

from activate_agility.audio.countdown import CountdownAudio
from activate_agility.core.assets import AssetStore
from activate_agility.ui.font import NumberFont

GAME_CONFIG_PATH = "images/scenes/game/game.json"
COUNTDOWN_TITLE_PATH = "images/scenes/game/countdown.png"


class Countdown:
    """Tracks and draws the 3-second round countdown."""

    def __init__(self, assets: AssetStore, font: NumberFont) -> None:
        self.font = font
        game_data = assets.load_json(GAME_CONFIG_PATH)

        title_img = assets.load_image(COUNTDOWN_TITLE_PATH)
        wd, ht = title_img.get_size()
        scaled_title = pygame.transform.scale(title_img, (wd * 2, ht * 2))
        title_rect = pygame.Rect(game_data["countdown_position"]["title"], scaled_title.get_size())
        self.title = (scaled_title, title_rect)

        self.number_positions: dict[int, list[int]] = {
            num: game_data["countdown_position"]["numbers"][str(num)] for num in range(3, -1, -1)
        }
        self.visible_delay_ms = 1000
        self.start_of_game = time.perf_counter()
        self.reset()

    def reset(self) -> None:
        self.time_remaining = 3
        self.last_count = time.perf_counter()
        self.time_is_visible = False

    def set_start_time(self, start_of_game: float) -> None:
        self.start_of_game = start_of_game

    def restart_tick(self) -> None:
        self.last_count = time.perf_counter()

    def shift_time(self, elapsed: float) -> None:
        """Advance internal timers by ``elapsed`` paused seconds to preserve remaining time."""
        self.start_of_game += elapsed
        self.last_count += elapsed

    def draw(self, display: pygame.Surface) -> None:
        display.blit(*self.title)
        if self.time_is_visible:
            self.font.render(
                display,
                str(self.time_remaining),
                self.number_positions[self.time_remaining],
                enlarge=5,
            )

    def update(self, audio: CountdownAudio) -> None:
        now = time.perf_counter()
        game_dt_ms = (now - self.start_of_game) * 1000
        count_dt_ms = (now - self.last_count) * 1000

        if not self.time_is_visible and game_dt_ms >= self.visible_delay_ms:
            self.time_is_visible = True

        if (
            game_dt_ms >= self.visible_delay_ms
            and self.time_remaining > 0
            and not audio.audio_played[self.time_remaining]
        ):
            audio.play(self.time_remaining)
            audio.audio_played[self.time_remaining] = True

        if (
            game_dt_ms >= self.visible_delay_ms + 1000
            and self.time_remaining > 0
            and count_dt_ms >= 1000
        ):
            self.time_remaining -= 1
            self.last_count = now
