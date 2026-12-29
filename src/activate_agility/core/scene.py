"""Scene interface, identifiers, transitions, and shared runtime context."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

import pygame

from activate_agility.core.config import (
    ASPECT_RATIO,
    DEFAULT_WINDOW_SIZE,
    DELTA_TIME_BASELINE,
    MIN_WINDOW_SIZE,
    ROOM_RECT,
    TARGET_FPS,
    VIRTUAL_SIZE,
)

if TYPE_CHECKING:
    from activate_agility.audio.color_identifier import SpecialColorAudioIdentifier
    from activate_agility.audio.countdown import CountdownAudio
    from activate_agility.audio.music import Music
    from activate_agility.audio.sound import Sound
    from activate_agility.core.assets import AssetStore
    from activate_agility.core.save import GameStatus
    from activate_agility.entities.player import Player
    from activate_agility.scenes.game.scene import GameScene
    from activate_agility.scenes.menu.widgets import MenuTiles
    from activate_agility.scenes.paused.widgets import PauseTiles
    from activate_agility.ui.cursors import CursorSet
    from activate_agility.ui.font import NumberFont
    from activate_agility.ui.panel import RoomBackground


class SceneId(Enum):
    """Identifiers for all navigable game scenes."""

    MENU = "menu"
    GAME = "game"
    PAUSED = "paused"
    OPTIONS = "options"
    GAMEOVER = "gameover"


@dataclass(frozen=True)
class SceneTransition:
    """Instruction returned by a scene to switch to another scene."""

    target: SceneId
    origin: SceneId | None = None
    reset_game: bool = False
    resume_game: bool = False
    skip_animation: bool = False


def fit_aspect_size(
    width: int,
    height: int,
    *,
    min_size: tuple[int, int] = MIN_WINDOW_SIZE,
    aspect_ratio: float = ASPECT_RATIO,
) -> tuple[int, int]:
    """Snap ``(width, height)`` to ``aspect_ratio`` while enforcing ``min_size``."""
    min_w, min_h = min_size
    clamped_w = max(min_w, width)
    clamped_h = max(min_h, height)
    if clamped_w / clamped_h >= aspect_ratio:
        snapped_h = max(min_h, int(round(clamped_w / aspect_ratio)))
        snapped_w = max(min_w, int(round(snapped_h * aspect_ratio)))
    else:
        snapped_w = max(min_w, int(round(clamped_h * aspect_ratio)))
        snapped_h = max(min_h, int(round(snapped_w / aspect_ratio)))
    return (snapped_w, snapped_h)


def compute_viewport(
    window_size: tuple[int, int],
    virtual_size: tuple[int, int] = VIRTUAL_SIZE,
) -> pygame.Rect:
    """Compute centered aspect-preserving viewport rect inside ``window_size``."""
    win_w, win_h = max(1, window_size[0]), max(1, window_size[1])
    target_ratio = virtual_size[0] / virtual_size[1]
    if win_w / win_h > target_ratio:
        vh = win_h
        vw = int(round(vh * target_ratio))
    else:
        vw = win_w
        vh = int(round(vw / target_ratio))
    vx = (win_w - vw) // 2
    vy = (win_h - vh) // 2
    return pygame.Rect(vx, vy, vw, vh)


def resolve_initial_windowed_size(
    monitor_size: tuple[int, int],
    saved_size: tuple[int, int] | None = None,
) -> tuple[int, int]:
    """Choose the initial windowed 16:9 size, preferring ``saved_size`` if provided."""
    if saved_size is not None:
        return fit_aspect_size(saved_size[0], saved_size[1])

    max_w = max(MIN_WINDOW_SIZE[0], monitor_size[0])
    max_h = max(MIN_WINDOW_SIZE[1], monitor_size[1])
    default_w, default_h = DEFAULT_WINDOW_SIZE
    if default_w <= max_w and default_h <= max_h:
        return (default_w, default_h)

    viewport = compute_viewport((max_w, max_h))
    return fit_aspect_size(viewport.width, viewport.height)


@dataclass
class WindowMetrics:
    """Virtual display dimensions, 16:9 viewport scaling, and frame delta timing."""

    monitor_size: tuple[int, int]
    virtual_rect: pygame.Rect = field(
        default_factory=lambda: pygame.Rect(0, 0, VIRTUAL_SIZE[0], VIRTUAL_SIZE[1])
    )
    room_rect: pygame.Rect = field(default_factory=lambda: pygame.Rect(*ROOM_RECT))
    framerate: int = TARGET_FPS
    fullscreen: bool = False
    last_windowed_size: tuple[int, int] = field(default_factory=lambda: DEFAULT_WINDOW_SIZE)
    window_size: tuple[int, int] = field(default_factory=lambda: DEFAULT_WINDOW_SIZE)
    viewport_rect: pygame.Rect = field(
        default_factory=lambda: pygame.Rect(0, 0, DEFAULT_WINDOW_SIZE[0], DEFAULT_WINDOW_SIZE[1])
    )
    last_time: float = field(default_factory=time.perf_counter)
    raw_dt: float = 0.0
    delta_time: float = 1.0

    def __post_init__(self) -> None:
        self.last_windowed_size = fit_aspect_size(
            self.last_windowed_size[0], self.last_windowed_size[1]
        )
        if self.fullscreen:
            self.window_size = (max(1, self.monitor_size[0]), max(1, self.monitor_size[1]))
        else:
            self.window_size = fit_aspect_size(self.window_size[0], self.window_size[1])
            self.last_windowed_size = self.window_size
        self.viewport_rect = compute_viewport(self.window_size, self.virtual_rect.size)

    @property
    def enlarge(self) -> float:
        """Uniform scale factor from virtual display to active viewport."""
        return self.viewport_rect.width / max(1, self.virtual_rect.width)

    def set_window_size(
        self,
        width: int,
        height: int,
        *,
        fullscreen: bool = False,
        maximized: bool = False,
    ) -> None:
        """Update tracked window size and recompute the centered 16:9 viewport."""
        self.fullscreen = fullscreen
        if fullscreen or maximized:
            self.window_size = (max(1, width), max(1, height))
        else:
            snapped = fit_aspect_size(width, height)
            self.window_size = snapped
            self.last_windowed_size = snapped
        self.viewport_rect = compute_viewport(self.window_size, self.virtual_rect.size)

    def screen_to_virtual(self, pos: tuple[float, float]) -> tuple[float, float]:
        """Convert physical window pixel coordinates to virtual 640x360 coordinates."""
        vx, vy, vw, vh = self.viewport_rect
        lx = (pos[0] - vx) * (self.virtual_rect.width / max(1, vw))
        ly = (pos[1] - vy) * (self.virtual_rect.height / max(1, vh))
        return (lx, ly)

    def update_delta_time(self) -> None:
        """Advance ``delta_time`` normalized to the 30 FPS baseline and record ``raw_dt``."""
        now = time.perf_counter()
        self.raw_dt = max(0.0, now - self.last_time)
        self.delta_time = min(self.raw_dt, 0.05) * DELTA_TIME_BASELINE
        self.last_time = now


@dataclass
class GameContext:
    """Shared services and entities accessible to every scene."""

    metrics: WindowMetrics
    assets: AssetStore
    save_path: Path
    status: GameStatus
    font: NumberFont
    background: RoomBackground
    player: Player
    cursors: CursorSet
    music: Music
    sound: Sound
    countdown_audio: CountdownAudio
    color_audio: SpecialColorAudioIdentifier
    game_scene: GameScene | None = None
    menu_tiles: MenuTiles | None = None
    pause_tiles: PauseTiles | None = None
    on_toggle_fullscreen: Callable[[bool], None] | None = None


class Scene(ABC):
    """Base contract for non-recursive scenes managed by ``GameEngine``."""

    def __init__(self, ctx: GameContext) -> None:
        self.ctx = ctx

    def on_enter(self, transition: SceneTransition) -> None:
        """Hook called whenever this scene becomes active."""

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        """Handle a single Pygame event and optionally request a transition."""

    @abstractmethod
    def update(self) -> SceneTransition | None:
        """Advance scene state for the current frame."""

    @abstractmethod
    def draw(self, display: pygame.Surface) -> None:
        """Render the scene onto the virtual 640x360 ``display`` surface."""

    def draw_cursor(self, display: pygame.Surface) -> None:
        """Render the active cursor (overridden by ``GameScene`` for crosshair logic)."""
        self.ctx.cursors.normal.draw(display)
