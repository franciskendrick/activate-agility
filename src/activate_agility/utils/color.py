"""Color and palette swapping utilities for pixel-art surfaces."""

from collections.abc import Mapping

import pygame

ColorRGB = tuple[int, int, int]


def color_swap(img: pygame.Surface, old_color: ColorRGB, new_color: ColorRGB) -> pygame.Surface:
    """Return a copy of ``img`` with ``old_color`` pixels replaced by ``new_color``."""
    result = pygame.Surface(img.get_size())
    result.fill(new_color)
    img.set_colorkey(old_color)
    result.blit(img, (0, 0))
    return result


def palette_swap(img: pygame.Surface, palette: Mapping[ColorRGB, ColorRGB]) -> pygame.Surface:
    """Apply a sequence of color substitutions and apply black as the colorkey."""
    swapped = img
    for old_color, new_color in palette.items():
        swapped = color_swap(swapped, old_color, new_color)
    swapped.set_colorkey((0, 0, 0))
    return swapped
