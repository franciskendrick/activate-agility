"""Shared room wall and modal panel background components."""

from collections.abc import Sequence

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import WALLS_POSITION


class RoomBackground:
    """Renders the static room border walls around the playfield."""

    def __init__(self, assets: AssetStore) -> None:
        self.walls = assets.load_image("images/common/walls.png")

    def draw_walls(self, display: pygame.Surface) -> None:
        display.blit(self.walls, WALLS_POSITION)


class PanelBackground:
    """Renders a static panel background image at a configured position."""

    def __init__(self, image: pygame.Surface, position: Sequence[int]) -> None:
        self.image = image
        self.rect = pygame.Rect(position, image.get_rect().size)

    def draw(self, display: pygame.Surface) -> None:
        display.blit(self.image, self.rect)
