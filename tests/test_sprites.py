"""Tests for sprite-sheet slicing and font glyph extraction."""

import pygame

from activate_agility.utils.sprites import (
    MARKER_END,
    MARKER_START,
    SEPARATOR_RED,
    clip_font_to_dict,
    clip_sheet_x,
    clip_sheet_y,
    separate_sets_x,
    separate_sets_y,
)


def _make_marked_sprite(
    sheet: pygame.Surface,
    x: int,
    y: int,
    w: int,
    h: int,
    color: tuple[int, int, int],
) -> None:
    sheet.set_at((x, y), MARKER_START)
    sheet.set_at((x + w + 1, y), MARKER_END)
    sheet.set_at((x, y + h + 1), MARKER_END)
    sheet.fill(color, pygame.Rect(x + 1, y + 1, w, h))


def test_clip_sheet_x_always_returns_list_even_for_single_sprite() -> None:
    sheet = pygame.Surface((10, 10))
    _make_marked_sprite(sheet, 0, 0, 3, 4, (12, 34, 56))
    sprites = clip_sheet_x(sheet)
    assert isinstance(sprites, list)
    assert len(sprites) == 1
    assert sprites[0].get_size() == (3, 4)
    assert sprites[0].get_at((0, 0))[:3] == (12, 34, 56)


def test_clip_sheet_y_handles_multiple_sprites() -> None:
    sheet = pygame.Surface((10, 20))
    _make_marked_sprite(sheet, 0, 0, 4, 3, (1, 2, 3))
    _make_marked_sprite(sheet, 0, 6, 4, 5, (4, 5, 6))
    sprites = clip_sheet_y(sheet)
    assert [s.get_size() for s in sprites] == [(4, 3), (4, 5)]
    assert sprites[1].get_at((0, 0))[:3] == (4, 5, 6)


def test_separate_sets_x_and_y() -> None:
    sheet_x = pygame.Surface((7, 3))
    sheet_x.set_at((2, 0), SEPARATOR_RED)
    sheet_x.set_at((6, 0), SEPARATOR_RED)
    cols = separate_sets_x(sheet_x, SEPARATOR_RED)
    assert [c.get_width() for c in cols] == [2, 3]

    sheet_y = pygame.Surface((3, 6))
    sheet_y.set_at((0, 2), SEPARATOR_RED)
    sheet_y.set_at((0, 5), SEPARATOR_RED)
    rows = separate_sets_y(sheet_y, SEPARATOR_RED)
    assert [r.get_height() for r in rows] == [2, 2]


def test_clip_font_to_dict_maps_characters() -> None:
    sheet = pygame.Surface((8, 4))
    sheet.set_at((2, 0), SEPARATOR_RED)
    sheet.set_at((6, 0), SEPARATOR_RED)
    glyphs = clip_font_to_dict(sheet, ["0", "1"])
    assert list(glyphs.keys()) == ["0", "1"]
    assert glyphs["0"].get_size() == (2, 4)
    assert glyphs["1"].get_size() == (3, 4)
