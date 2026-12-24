"""Sprite-sheet slicing and bitmap-font extraction utilities."""

from collections.abc import Sequence

import pygame

SEPARATOR_RED = (255, 0, 0, 255)
MARKER_START = (255, 0, 255, 255)  # magenta
MARKER_END = (0, 255, 255, 255)  # cyan


def clip(
    sheet: pygame.Surface,
    pos: tuple[int, int],
    size: tuple[int, int],
) -> pygame.Surface:
    """Extract a subsurface rectangle from ``sheet``."""
    clip_rect = pygame.Rect(pos, size)
    sheet.set_clip(clip_rect)
    return sheet.subsurface(sheet.get_clip())


def separate_sets_x(
    sheet: pygame.Surface,
    separator_color: tuple[int, int, int] | tuple[int, int, int, int] = SEPARATOR_RED,
) -> list[pygame.Surface]:
    """Split a sheet horizontally at columns marked by ``separator_color`` at ``y=0``."""
    target = (*separator_color, 255) if len(separator_color) == 3 else separator_color
    segments: list[pygame.Surface] = []
    width = 0
    for x in range(sheet.get_width()):
        if sheet.get_at((x, 0)) == target:
            segments.append(clip(sheet, (x - width, 0), (width, sheet.get_height())))
            width = 0
        else:
            width += 1
    return segments


def separate_sets_y(
    sheet: pygame.Surface,
    separator_color: tuple[int, int, int] | tuple[int, int, int, int] = SEPARATOR_RED,
) -> list[pygame.Surface]:
    """Split a sheet vertically at rows marked by ``separator_color`` at ``x=0``."""
    target = (*separator_color, 255) if len(separator_color) == 3 else separator_color
    segments: list[pygame.Surface] = []
    height = 0
    for y in range(sheet.get_height()):
        if sheet.get_at((0, y)) == target:
            segments.append(clip(sheet, (0, y - height), (sheet.get_width(), height)))
            height = 0
        else:
            height += 1
    return segments


def clip_sheet_x(sheet: pygame.Surface, y: int = 0) -> list[pygame.Surface]:
    """Extract sprites laid out horizontally using magenta/cyan corner markers."""
    images: list[pygame.Surface] = []
    for x in range(sheet.get_width()):
        if sheet.get_at((x, y)) == MARKER_START:
            wd = 1
            while sheet.get_at((x + wd, y)) != MARKER_END:
                wd += 1
            ht = 1
            while sheet.get_at((x, y + ht)) != MARKER_END:
                ht += 1
            images.append(clip(sheet, (x + 1, y + 1), (wd - 1, ht - 1)))
    return images


def clip_sheet_y(sheet: pygame.Surface, x: int = 0) -> list[pygame.Surface]:
    """Extract sprites laid out vertically using magenta/cyan corner markers."""
    images: list[pygame.Surface] = []
    for y in range(sheet.get_height()):
        if sheet.get_at((x, y)) == MARKER_START:
            wd = 1
            while sheet.get_at((x + wd, y)) != MARKER_END:
                wd += 1
            ht = 1
            while sheet.get_at((x, y + ht)) != MARKER_END:
                ht += 1
            images.append(clip(sheet, (x + 1, y + 1), (wd - 1, ht - 1)))
    return images


def clip_font_to_dict(
    font_sheet: pygame.Surface,
    order: Sequence[str],
    separator_color: tuple[int, int, int, int] = SEPARATOR_RED,
) -> dict[str, pygame.Surface]:
    """Map characters in ``order`` to clipped glyph surfaces from ``font_sheet``."""
    glyphs = separate_sets_x(font_sheet, separator_color)
    return dict(zip(order, glyphs, strict=False))
