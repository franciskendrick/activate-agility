"""Custom pixel-art mouse cursors and ability-ready transition animation."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.utils.sprites import clip_sheet_x

if TYPE_CHECKING:
    from activate_agility.core.scene import WindowMetrics
    from activate_agility.entities.player import Player


class NormalCursor:
    """Default pointer cursor drawn on the virtual display."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.metrics = metrics
        self.img = assets.load_image("images/cursors/normal_cursor.png")
        self.rect = self.img.get_rect()
        self.update()

    def draw(self, display: pygame.Surface) -> None:
        if pygame.mouse.get_focused():
            display.blit(self.img, self.rect)

    def update(self) -> None:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        self.rect.x = int(mouse_x / self.metrics.enlarge)
        self.rect.y = int(mouse_y / self.metrics.enlarge)


class SkillCrosshair:
    """Crosshair cursor shown when teleport mana is full."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.metrics = metrics
        self.img = assets.load_image("images/cursors/skill_crosshair.png")
        self.rect = self.img.get_rect()
        self.update()

    def draw(self, display: pygame.Surface) -> None:
        if pygame.mouse.get_focused():
            display.blit(self.img, self.rect)

    def update(self) -> None:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        self.rect.center = (
            int(mouse_x / self.metrics.enlarge),
            int(mouse_y / self.metrics.enlarge),
        )


class CursorTransition:
    """Transition animation played when mana fills up before showing the crosshair."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.metrics = metrics
        self.offset = (-7, -7)
        sheet = assets.load_image("images/cursors/cursor_to_crosshair.png")
        self.images = clip_sheet_x(sheet)
        self.frame_limit = 25
        self.reset()
        self.rect = self.images[0].get_rect()

    def reset(self) -> None:
        self.idx = 0
        self.is_finished = False

    def draw(self, display: pygame.Surface) -> None:
        if pygame.mouse.get_focused():
            if self.idx >= self.frame_limit:
                self.idx = self.frame_limit - 1
                self.is_finished = True
            display.blit(self.images[self.idx], self.rect)

        if not self.is_finished:
            self.idx += 1

    def update(self, player: Player) -> None:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        x_offset, y_offset = self.offset
        self.rect.center = (
            int((mouse_x - x_offset) / self.metrics.enlarge),
            int((mouse_y - y_offset) / self.metrics.enlarge),
        )

        if player.stats["mana"] != player.maximum_stats["mana"] and self.is_finished:
            self.reset()


class CursorSet:
    """Groups the normal pointer, skill crosshair, and transition animation."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.normal = NormalCursor(assets, metrics)
        self.crosshair = SkillCrosshair(assets, metrics)
        self.transition = CursorTransition(assets, metrics)

    def update_basic(self) -> None:
        self.normal.update()
        self.crosshair.update()
