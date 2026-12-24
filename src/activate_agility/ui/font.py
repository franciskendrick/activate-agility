"""Bitmap number font renderer shared via composition."""

from collections.abc import Sequence

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import DEFAULT_TEXT_COLOR, FONT_COLORS
from activate_agility.utils.color import ColorRGB, color_swap
from activate_agility.utils.sprites import clip_font_to_dict

NUMBER_FONT_PATH = "fonts/number_font.png"
GLYPH_ORDER = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ":", ","]


class NumberFont:
    """Pre-rendered color-swapped bitmap font for scores, timers, and countdowns."""

    def __init__(self, assets: AssetStore) -> None:
        font_sheet = assets.load_image(NUMBER_FONT_PATH, convert=True)
        self.characters: dict[ColorRGB, dict[str, pygame.Surface]] = {}
        for color in FONT_COLORS:
            swapped = color_swap(font_sheet, DEFAULT_TEXT_COLOR, color)
            swapped.set_colorkey((0, 0, 0))
            self.characters[color] = clip_font_to_dict(swapped, GLYPH_ORDER)

        self.character_spacing = 1
        self.space_width = 3

    def render(
        self,
        display: pygame.Surface,
        text: str,
        pos: Sequence[int] | tuple[int, int],
        enlarge: int = 2,
        color: ColorRGB = DEFAULT_TEXT_COLOR,
    ) -> None:
        """Render ``text`` onto ``display`` at ``pos`` with integer scaling."""
        layer = pygame.Surface(display.get_size(), pygame.SRCALPHA)
        x, y = pos
        x_offset = 0
        glyphs = self.characters[color]

        for char in text:
            if char == " ":
                x_offset += self.space_width + self.character_spacing
                continue
            glyph = glyphs[char]
            wd, ht = glyph.get_size()
            scaled = pygame.transform.scale(glyph, (wd * enlarge, ht * enlarge))
            layer.blit(scaled, (x + x_offset, y))
            x_offset += scaled.get_width() + self.character_spacing

        display.blit(layer, (0, 0))

    def get_font_rect(
        self,
        text: str,
        pos: Sequence[int] | tuple[int, int],
        enlarge: int = 2,
        color: ColorRGB = DEFAULT_TEXT_COLOR,
    ) -> pygame.Rect:
        """Return the bounding rectangle of rendered ``text`` in ``color``."""
        glyphs = self.characters[color]
        width = 0
        heights: list[int] = []

        for char in text:
            if char == " ":
                width += self.space_width + self.character_spacing
                continue
            glyph = glyphs[char]
            width += glyph.get_width() + self.character_spacing
            heights.append(glyph.get_height())

        height = max(heights) if heights else 0
        return pygame.Rect(pos[0], pos[1], width * enlarge, height * enlarge)
