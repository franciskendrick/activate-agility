"""Game-over status panel, duration formatting, and drop-down animation."""

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import STATUS_TEXT_COLOR
from activate_agility.ui.animation import DropDownStep, normalize_positions
from activate_agility.ui.font import NumberFont

GAMEOVER_CONFIG_PATH = "images/scenes/gameover/gameover.json"


def split_duration(endtime_seconds: float) -> dict[str, str]:
    """Format elapsed seconds into zero-padded ``HH:``, ``MM:``, ``SS:``, ``ms`` strings."""
    total = max(0.0, float(endtime_seconds))
    minutes, seconds = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    sec_str, ms_str = f"{seconds:.2f}".split(".")
    return {
        "hours": f"{int(hours):02d}:",
        "minutes": f"{int(minutes):02d}:",
        "seconds": f"{int(sec_str):02d}:",
        "milliseconds": ms_str,
    }


class GameOverStatus:
    """Renders final score, high score, and session duration."""

    def __init__(
        self,
        assets: AssetStore,
        font: NumberFont,
        score: int,
        highscore: int,
        endtime_seconds: float,
    ) -> None:
        self.font = font
        gameover_data = assets.load_json(GAMEOVER_CONFIG_PATH)
        positions = gameover_data["status_positions"]

        board_img = assets.load_image("images/scenes/gameover/status_bkg.png")
        self.board = (board_img, pygame.Rect(positions["board"], board_img.get_size()))
        self.score_text = f"{score:,}"
        self.score_pos = positions["score"]
        self.highscore_text = f"{highscore:,}"
        self.highscore_pos = positions["highscore"]
        self.endtime_text = split_duration(endtime_seconds)
        self.endtime_pos = positions["endtime"]
        self.endtime_colors = {
            name: tuple(color) for name, color in gameover_data["endtime_textcolor"].items()
        }

    def draw(self, display: pygame.Surface) -> None:
        display.blit(*self.board)
        self.font.render(
            display, self.score_text, self.score_pos, enlarge=1, color=STATUS_TEXT_COLOR
        )
        self.font.render(
            display, self.highscore_text, self.highscore_pos, enlarge=1, color=STATUS_TEXT_COLOR
        )
        for name, text in self.endtime_text.items():
            self.font.render(
                display,
                text,
                self.endtime_pos[name],
                enlarge=1,
                color=self.endtime_colors[name],  # type: ignore[arg-type]
            )


class GameOverDropDown:
    """Slide-in drop-down reveal animation for the game-over panel."""

    def __init__(self, assets: AssetStore, font: NumberFont, status: GameOverStatus) -> None:
        self.font = font
        gameover_data = assets.load_json(GAMEOVER_CONFIG_PATH)
        self.dropdown_image = assets.load_image("images/scenes/gameover/drop_down.png")
        self.dropdown_positions = normalize_positions(
            gameover_data["dropdown_positions"]["background"]
        )
        self.status_positions = {
            name: normalize_positions(pos_list)
            for name, pos_list in gameover_data["dropdown_positions"]["status"].items()
        }
        self.status_text = {
            "score": status.score_text,
            "highscore": status.highscore_text,
            "endtime": status.endtime_text,
        }
        self.endtime_orig_positions = gameover_data["status_positions"]["endtime"]
        self.endtime_colors = status.endtime_colors
        self.step = DropDownStep(frame_limit=7)

    @property
    def active(self) -> bool:
        return self.step.active

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        frame = self.step.current_frame(delta_time)
        bg_pos = self.dropdown_positions[frame]
        if bg_pos is not None:
            display.blit(self.dropdown_image, bg_pos)

        for name, value in self.status_text.items():
            pos = self.status_positions[name][frame]
            if pos is None:
                continue
            if name != "endtime":
                self.font.render(display, str(value), pos, enlarge=1, color=STATUS_TEXT_COLOR)
            else:
                for measure_name, measure_text in value.items():  # type: ignore[union-attr]
                    measure_pos = (self.endtime_orig_positions[measure_name][0], pos[1])
                    self.font.render(
                        display,
                        measure_text,
                        measure_pos,
                        enlarge=1,
                        color=self.endtime_colors[measure_name],  # type: ignore[arg-type]
                    )
        self.step.advance()
