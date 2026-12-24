"""Player shrink/grow animation played during teleportation."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.timing import frame_multiplier
from activate_agility.utils.sprites import clip_sheet_x, separate_sets_y

if TYPE_CHECKING:
    from activate_agility.core.scene import WindowMetrics

PLAYER_CONFIG_PATH = "images/player/player.json"
SIZE_SHEET_PATH = "images/player/size_decreasing.png"


class TeleportSizeDecrease:
    """Renders directional shrink (departure) and grow (arrival) player sprites."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.metrics = metrics
        player_data = assets.load_json(PLAYER_CONFIG_PATH)

        spriteset = assets.load_image(SIZE_SHEET_PATH)
        rows = separate_sets_y(spriteset, (255, 0, 0))
        directions = player_data["direction_order"]

        decreasing = {
            name: clip_sheet_x(row) for name, row in zip(directions, rows, strict=False)
        }
        increasing = {
            name: list(reversed(clip_sheet_x(row)))
            for name, row in zip(directions, rows, strict=False)
        }

        self.images: dict[str, dict[str, list[pygame.Surface]]] = {
            "disapparition": decreasing,
            "apparition": increasing,
        }
        self.positions: dict[str, tuple[int, int]] = {
            "disapparition": (0, 0),
            "apparition": (0, 0),
        }
        self.reset()

    def init_positions(
        self,
        from_position: tuple[int, int],
        destination_position: tuple[int, int],
    ) -> None:
        self.positions = {
            "disapparition": from_position,
            "apparition": destination_position,
        }

    def reset(self) -> None:
        self.disapparition_idx = 0
        self.has_disapparated = False
        self.disapparition_flimit = 3

        self.apparition_idx = 0
        self.has_apparated = False
        self.apparition_flimit = 3

    def draw_disapparition(self, display: pygame.Surface, direction: str) -> None:
        if self.has_disapparated:
            return
        multiplier = frame_multiplier(self.metrics.delta_time, 3)
        limit = self.disapparition_flimit * multiplier
        if self.disapparition_idx >= limit:
            self.disapparition_idx = limit - 1
            self.has_disapparated = True

        img = self.images["disapparition"][direction][self.disapparition_idx // multiplier]
        display.blit(img, self.positions["disapparition"])
        self.disapparition_idx += 1

    def draw_apparition(self, display: pygame.Surface, direction: str) -> None:
        if self.has_apparated:
            return
        multiplier = frame_multiplier(self.metrics.delta_time, 3)
        limit = self.apparition_flimit * multiplier
        if self.apparition_idx >= limit:
            self.apparition_idx = limit - 1
            self.has_apparated = True

        img = self.images["apparition"][direction][self.apparition_idx // multiplier]
        display.blit(img, self.positions["apparition"])
        self.apparition_idx += 1
