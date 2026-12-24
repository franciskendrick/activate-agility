"""Playfield tile grid generation, rendering, and win/loss animations."""

import random

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import (
    BLACK_TILE_INDEX,
    COLOR_MAX_COUNT,
    NORMAL_COLOR_COUNT,
    SPECIAL_TILE_COUNT,
    TILE_GRID_COLS,
    TILE_GRID_ROWS,
    TILE_OFFSET,
    TILE_SIZE,
)
from activate_agility.core.timing import frame_multiplier
from activate_agility.utils.sprites import clip_sheet_x

TILES_SHEET_PATH = "images/scenes/game/tiles.png"
TOTAL_COLOR_INDICES = NORMAL_COLOR_COUNT + 1  # 0..5 colors + 6 black

TileCell = tuple[int, pygame.Surface, pygame.Rect]


class TileGrid:
    """Manages the 36x17 colored tile floor and target special tiles."""

    def __init__(self, assets: AssetStore) -> None:
        self.images = clip_sheet_x(assets.load_image(TILES_SHEET_PATH))
        self.reset()

    def reset(self) -> None:
        """Regenerate target tiles, randomized grid colors, and win/loss state."""
        self.special_tile_color = random.randint(0, NORMAL_COLOR_COUNT - 1)
        self.special_tile_positions = self._choose_special_tile_positions()
        self.special_tile_rects: list[pygame.Rect] = []
        self.tiles = self._build_grid()

        self.remaining_coords: list[tuple[int, int]] = [
            (x, y)
            for x in range(TILE_GRID_COLS)
            for y in range(TILE_GRID_ROWS)
            if (x, y) not in self.special_tile_positions
        ]
        self.dissipated = False

    def _build_grid(self) -> list[list[TileCell]]:
        color_counts = {i: 0 for i in range(TOTAL_COLOR_INDICES) if i != self.special_tile_color}
        blacklisted_all = [self.special_tile_color]
        grid: list[list[TileCell]] = []

        for x in range(TILE_GRID_COLS):
            column: list[TileCell] = []
            grid.append(column)
            for y in range(TILE_GRID_ROWS):
                rect = self._get_tile_rect(x, y)
                if (x, y) in self.special_tile_positions:
                    color = self.special_tile_color
                    self.special_tile_rects.append(rect)
                else:
                    neighbor_blacklist = self._neighbor_colors(grid, x, y)
                    blacklist = list(dict.fromkeys(blacklisted_all + neighbor_blacklist))
                    choices = self._pick_choices(blacklist)
                    color = random.choice(choices)
                    color_counts[color] += 1
                    self._blacklist_overpopulated(blacklisted_all, color_counts)

                column.append((color, self.images[color], rect))
        return grid

    def draw(self, display: pygame.Surface) -> None:
        for column in self.tiles:
            for _, image, rect in column:
                display.blit(image, rect)

    def apply_win_state(self) -> None:
        """Fill all tiles with the target color and highlight special tiles black."""
        target_img = self.images[self.special_tile_color]
        for x, column in enumerate(self.tiles):
            for y, (_, _, rect) in enumerate(column):
                self.tiles[x][y] = (self.special_tile_color, target_img, rect)

        black_img = self.images[BLACK_TILE_INDEX]
        for x, y in self.special_tile_positions:
            _, _, rect = self.tiles[x][y]
            self.tiles[x][y] = (BLACK_TILE_INDEX, black_img, rect)

    def step_loss_dissipation(self, delta_time: float) -> None:
        """Randomly turn non-special tiles into the target color until all dissipate."""
        if self.dissipated:
            return

        multiplier = frame_multiplier(delta_time, 30)
        batch_size = max(1, 360 // multiplier)
        target_img = self.images[self.special_tile_color]

        for _ in range(batch_size):
            if not self.remaining_coords:
                self.dissipated = True
                break
            x, y = random.choice(self.remaining_coords)
            _, _, rect = self.tiles[x][y]
            self.tiles[x][y] = (self.special_tile_color, target_img, rect)
            self.remaining_coords.remove((x, y))

        if not self.remaining_coords:
            self.dissipated = True

    def _choose_special_tile_positions(self) -> list[tuple[int, int]]:
        # NOTE: The original implementation kept empty x_blacklist/y_blacklist lists
        # (effectively allowing duplicate rows/cols or positions). Preserved here to
        # keep exact original spawning behavior.
        positions: list[tuple[int, int]] = []
        for _ in range(SPECIAL_TILE_COUNT):
            positions.append(
                (
                    random.randrange(TILE_GRID_COLS),
                    random.randrange(TILE_GRID_ROWS),
                )
            )
        return positions

    @staticmethod
    def _neighbor_colors(grid: list[list[TileCell]], x: int, y: int) -> list[int]:
        limit = random.randint(4, 8)
        neighbors = [
            (x + 1, y),
            (x - 1, y),
            (x, y + 1),
            (x, y - 1),
            (x + 1, y - 1),
            (x - 1, y - 1),
            (x + 1, y + 1),
            (x - 1, y + 1),
        ]
        if limit < 8:
            neighbors.pop(random.randint(0, limit))

        colors: list[int] = []
        for nx, ny in neighbors:
            if 0 <= nx < len(grid) and 0 <= ny < len(grid[nx]):
                colors.append(grid[nx][ny][0])
        return colors

    def _pick_choices(self, blacklist: list[int]) -> list[int]:
        if len(blacklist) >= TOTAL_COLOR_INDICES:
            fallback = random.choice(
                [i for i in range(TOTAL_COLOR_INDICES) if i != self.special_tile_color]
            )
            blacklist.remove(fallback)
        return [i for i in range(TOTAL_COLOR_INDICES) if i not in blacklist]

    @staticmethod
    def _blacklist_overpopulated(
        blacklisted_all: list[int],
        color_counts: dict[int, int],
    ) -> None:
        for color, count in color_counts.items():
            if count >= COLOR_MAX_COUNT and color not in blacklisted_all:
                blacklisted_all.append(color)

    @staticmethod
    def _get_tile_rect(x: int, y: int) -> pygame.Rect:
        offset_x, offset_y = TILE_OFFSET
        return pygame.Rect(
            offset_x + x * TILE_SIZE,
            offset_y + y * TILE_SIZE,
            TILE_SIZE,
            TILE_SIZE,
        )
