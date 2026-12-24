"""Tests for pixel color and palette swapping utilities."""

import pygame

from activate_agility.utils.color import color_swap, palette_swap


def test_color_swap_replaces_target_pixels_only() -> None:
    surface = pygame.Surface((2, 1))
    surface.set_at((0, 0), (10, 20, 30))
    surface.set_at((1, 0), (40, 50, 60))

    result = color_swap(surface.copy(), (10, 20, 30), (200, 100, 50))
    assert result.get_at((0, 0))[:3] == (200, 100, 50)
    assert result.get_at((1, 0))[:3] == (40, 50, 60)


def test_palette_swap_applies_mapping_and_colorkey() -> None:
    surface = pygame.Surface((2, 1))
    surface.set_at((0, 0), (10, 10, 10))
    surface.set_at((1, 0), (20, 20, 20))

    result = palette_swap(surface.copy(), {(10, 10, 10): (100, 0, 0), (20, 20, 20): (0, 100, 0)})
    assert result.get_at((0, 0))[:3] == (100, 0, 0)
    assert result.get_at((1, 0))[:3] == (0, 100, 0)
    assert result.get_colorkey()[:3] == (0, 0, 0)
