"""Scene interface, identifiers, transitions, and shared runtime context."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

import pygame

from activate_agility.core.config import (
    DELTA_TIME_BASELINE,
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


@dataclass
class WindowMetrics:
    """Virtual display dimensions, monitor scaling, and frame delta timing."""

    monitor_size: tuple[int, int]
    virtual_rect: pygame.Rect = field(
        default_factory=lambda: pygame.Rect(0, 0, VIRTUAL_SIZE[0], VIRTUAL_SIZE[1])
    )
    room_rect: pygame.Rect = field(default_factory=lambda: pygame.Rect(*ROOM_RECT))
    framerate: int = TARGET_FPS
    last_time: float = field(default_factory=time.perf_counter)
    delta_time: float = 1.0

    @property
    def enlarge(self) -> float:
        """Uniform scale factor from virtual display to physical window."""
        return max(
            self.monitor_size[0] / self.virtual_rect.width,
            self.monitor_size[1] / self.virtual_rect.height,
        )

    @property
    def window_size(self) -> tuple[int, int]:
        """Scaled physical window size in pixels."""
        scale = self.enlarge
        return (int(self.virtual_rect.width * scale), int(self.virtual_rect.height * scale))

    def update_delta_time(self) -> None:
        """Advance ``delta_time`` normalized to the 30 FPS baseline."""
        now = time.perf_counter()
        self.delta_time = (now - self.last_time) * DELTA_TIME_BASELINE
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
