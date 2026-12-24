"""Tests for the gameplay TileGrid."""

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import (
    BLACK_TILE_INDEX,
    SPECIAL_TILE_COUNT,
    TILE_GRID_COLS,
    TILE_GRID_ROWS,
)
from activate_agility.scenes.game.tiles import TileGrid


def test_tile_grid_dimensions_and_special_tiles(asset_store: AssetStore) -> None:
    grid = TileGrid(asset_store)
    assert len(grid.tiles) == TILE_GRID_COLS
    assert all(len(col) == TILE_GRID_ROWS for col in grid.tiles)
    assert len(grid.special_tile_positions) == SPECIAL_TILE_COUNT
    assert 0 <= grid.special_tile_color <= 5


def test_apply_win_state_colors_tiles(asset_store: AssetStore) -> None:
    grid = TileGrid(asset_store)
    grid.apply_win_state()
    special = set(grid.special_tile_positions)
    for x in range(TILE_GRID_COLS):
        for y in range(TILE_GRID_ROWS):
            color = grid.tiles[x][y][0]
            if (x, y) in special:
                assert color == BLACK_TILE_INDEX
            else:
                assert color == grid.special_tile_color


def test_loss_dissipation_completes(asset_store: AssetStore) -> None:
    grid = TileGrid(asset_store)
    for _ in range(200):
        grid.step_loss_dissipation(delta_time=1.0)
        if grid.dissipated:
            break
    assert grid.dissipated is True
    assert grid.remaining_coords == []
