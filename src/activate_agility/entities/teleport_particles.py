"""Teleportation particle animations (disapparition and apparition)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.timing import frame_multiplier
from activate_agility.utils.sprites import clip_sheet_x

if TYPE_CHECKING:
    from activate_agility.core.scene import WindowMetrics

PLAYER_CONFIG_PATH = "images/player/player.json"
PARTICLES_IMAGE_PATH = "images/player/teleportation_particles.png"


class TeleportationParticles:
    """Plays departure and arrival particle bursts for player teleportation."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.metrics = metrics
        self._player_data = assets.load_json(PLAYER_CONFIG_PATH)

        spriteset = assets.load_image(PARTICLES_IMAGE_PATH)
        frames = clip_sheet_x(spriteset)
        self.images: dict[str, list[pygame.Surface]] = {
            "disapparition": frames,
            "apparition": [frames[idx] for idx in self._player_data["apparition_index_order"]],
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
        offset_x, offset_y = self._player_data["teleportationparticles_offset"]
        self.positions = {
            "disapparition": (from_position[0] - offset_x, from_position[1] - offset_y),
            "apparition": (
                destination_position[0] - offset_x,
                destination_position[1] - offset_y,
            ),
        }

    def reset(self) -> None:
        self.disapparition_idx = 0
        self.has_disapparated = False
        self.disapparition_flimit = 8

        self.apparition_idx = 0
        self.has_apparated = False
        self.apparition_flimit = 6

    def draw_disapparition(self, display: pygame.Surface) -> None:
        if self.has_disapparated:
            return
        multiplier = frame_multiplier(self.metrics.delta_time, 3)
        limit = self.disapparition_flimit * multiplier
        if self.disapparition_idx >= limit:
            self.disapparition_idx = limit - 1
            self.has_disapparated = True

        img = self.images["disapparition"][self.disapparition_idx // multiplier]
        display.blit(img, self.positions["disapparition"])
        self.disapparition_idx += 1

    def draw_apparition(self, display: pygame.Surface) -> None:
        multiplier = frame_multiplier(self.metrics.delta_time, 3)
        if not self.has_apparated and self.disapparition_idx >= 7 * multiplier:
            limit = self.apparition_flimit * multiplier
            if self.apparition_idx >= limit:
                self.apparition_idx = limit - 1
                self.has_apparated = True

            img = self.images["apparition"][self.apparition_idx // multiplier]
            display.blit(img, self.positions["apparition"])
            self.apparition_idx += 1
