"""Core engine constants and default configuration values."""

APP_NAME = "activate-agility"
WINDOW_TITLE = "Activate: Agility"

VIRTUAL_SIZE = (640, 360)
MIN_WINDOW_SIZE = VIRTUAL_SIZE
DEFAULT_WINDOW_SIZE = (1280, 720)
ASPECT_RATIO = VIRTUAL_SIZE[0] / VIRTUAL_SIZE[1]
ROOM_RECT = (32, 60, 576, 272)
WALLS_POSITION = (26, 54)
BACKGROUND_COLOR = (16, 20, 31)

TARGET_FPS = 30
DELTA_TIME_BASELINE = 30

# Game tile grid
TILE_GRID_COLS = 36
TILE_GRID_ROWS = 17
TILE_SIZE = 16
TILE_OFFSET = (32, 60)
SPECIAL_TILE_COUNT = 3
NORMAL_COLOR_COUNT = 6
BLACK_TILE_INDEX = 6
COLOR_MAX_COUNT = 102

# Player stats
MAX_PLAYER_STATS: dict[str, int] = {
    "health": 3,
    "mana": 5,
    "stamina": 20,
}

INITIAL_PLAYER_STATS: dict[str, int] = {
    "health": 3,
    "mana": 0,
    "stamina": 20,
}

# Colors
DEFAULT_TEXT_COLOR = (235, 237, 233)
STATUS_TEXT_COLOR = (70, 130, 50)
FONT_COLORS: tuple[tuple[int, int, int], ...] = (
    (37, 86, 46),
    (70, 130, 50),
    (117, 167, 67),
    (162, 62, 140),
    (235, 237, 233),
)
