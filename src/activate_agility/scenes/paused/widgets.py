"""Paused scene overlay tiles, status panel, and drop-down widgets."""

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import STATUS_TEXT_COLOR
from activate_agility.core.timing import frame_multiplier
from activate_agility.ui.animation import DropDownStep, normalize_positions
from activate_agility.ui.font import NumberFont
from activate_agility.utils.sprites import clip_sheet_y

PAUSED_CONFIG_PATH = "images/scenes/paused/paused.json"


class PauseTiles:
    """One-shot tile fade/overlay animation shown behind the pause menu."""

    def __init__(self, assets: AssetStore) -> None:
        paused_data = assets.load_json(PAUSED_CONFIG_PATH)
        self.frames = clip_sheet_y(assets.load_image("images/scenes/paused/tiles_animation.png"))
        self.position = paused_data["tiles_position"]
        self.idx = 0
        self.active = True
        self.frame_limit = 7

    def finish(self) -> None:
        """Jump immediately to the final turned-off (gray) tile frame."""
        self.active = False

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        if not self.active:
            display.blit(self.frames[-1], self.position)
            return

        multiplier = frame_multiplier(delta_time, 3)
        limit = self.frame_limit * multiplier
        if self.idx >= limit:
            self.idx = limit - 1
            self.active = False

        display.blit(self.frames[self.idx // multiplier], self.position)
        if self.active:
            self.idx += 1


class PauseStatus:
    """Displays current score and high score inside the pause panel."""

    def __init__(
        self,
        assets: AssetStore,
        font: NumberFont,
        score: int,
        highscore: int,
    ) -> None:
        self.font = font
        paused_data = assets.load_json(PAUSED_CONFIG_PATH)
        positions = paused_data["status_positions"]

        board_img = assets.load_image("images/scenes/paused/status_bkg.png")
        self.board = (board_img, pygame.Rect(positions["board"], board_img.get_size()))
        self.score_text = f"{score:,}"
        self.score_pos = positions["score"]
        self.highscore_text = f"{highscore:,}"
        self.highscore_pos = positions["highscore"]

    def draw(self, display: pygame.Surface) -> None:
        display.blit(*self.board)
        self.font.render(
            display, self.score_text, self.score_pos, enlarge=1, color=STATUS_TEXT_COLOR
        )
        self.font.render(
            display, self.highscore_text, self.highscore_pos, enlarge=1, color=STATUS_TEXT_COLOR
        )


class PauseDropDown:
    """Slide-in drop-down reveal animation for the paused panel."""

    def __init__(
        self,
        assets: AssetStore,
        font: NumberFont,
        score_text: str,
        highscore_text: str,
    ) -> None:
        self.font = font
        paused_data = assets.load_json(PAUSED_CONFIG_PATH)
        self.dropdown_image = assets.load_image("images/scenes/paused/drop_down.png")
        self.dropdown_positions = normalize_positions(
            paused_data["dropdown_positions"]["background"]
        )
        self.status_text = {"score": score_text, "highscore": highscore_text}
        self.status_positions = {
            name: normalize_positions(pos_list)
            for name, pos_list in paused_data["dropdown_positions"]["status"].items()
        }
        self.step = DropDownStep(frame_limit=7)

    @property
    def active(self) -> bool:
        return self.step.active

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        frame = self.step.current_frame(delta_time)
        bg_pos = self.dropdown_positions[frame]
        if bg_pos is not None:
            display.blit(self.dropdown_image, bg_pos)

        for name, text in self.status_text.items():
            pos = self.status_positions[name][frame]
            if pos is not None:
                self.font.render(display, text, pos, enlarge=1, color=STATUS_TEXT_COLOR)
        self.step.advance()
