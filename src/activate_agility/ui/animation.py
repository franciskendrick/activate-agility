"""Reusable UI animations (looping titles and drop-down panel reveals)."""

from collections.abc import Sequence

import pygame

from activate_agility.core.timing import frame_multiplier
from activate_agility.utils.sprites import clip_sheet_y


def normalize_positions(raw_positions: Sequence[Sequence[int | None]]) -> list[list[int] | None]:
    """Convert JSON ``[null, null]`` placeholders into ``None`` entries."""
    result: list[list[int] | None] = []
    for pos in raw_positions:
        if pos[0] is None or pos[1] is None:
            result.append(None)
        else:
            result.append([int(pos[0]), int(pos[1])])
    return result


class AnimatedTitle:
    """Looping sprite-sheet title animation shared across modal and menu scenes."""

    def __init__(
        self,
        spriteset: pygame.Surface,
        position: Sequence[int],
        *,
        scale: int = 2,
        frame_base: int = 5,
    ) -> None:
        self.idx = 0
        self.frame_base = frame_base
        self.frames: list[tuple[pygame.Surface, pygame.Rect]] = []
        for frame in clip_sheet_y(spriteset):
            wd, ht = frame.get_size()
            scaled = pygame.transform.scale(frame, (wd * scale, ht * scale))
            rect = pygame.Rect(position, scaled.get_rect().size)
            self.frames.append((scaled, rect))

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        multiplier = frame_multiplier(delta_time, self.frame_base)
        if self.idx >= len(self.frames) * multiplier:
            self.idx = 0

        img, rect = self.frames[self.idx // multiplier]
        display.blit(img, rect)
        self.idx += 1


class DropDownStep:
    """Tracks frame advancement for a drop-down panel reveal animation."""

    def __init__(self, frame_limit: int, frame_base: int = 3) -> None:
        self.idx = 0
        self.active = True
        self.frame_limit = frame_limit
        self.frame_base = frame_base

    def current_frame(self, delta_time: float) -> int:
        multiplier = frame_multiplier(delta_time, self.frame_base)
        if self.idx >= self.frame_limit * multiplier:
            self.idx = (self.frame_limit * multiplier) - 1
            self.active = False
        return self.idx // multiplier

    def advance(self) -> None:
        if self.active:
            self.idx += 1
