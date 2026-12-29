"""Main non-recursive game engine and scene state machine."""

from __future__ import annotations

import pygame

from activate_agility.audio import CountdownAudio, Music, Sound, SpecialColorAudioIdentifier
from activate_agility.core.assets import AssetStore
from activate_agility.core.config import BACKGROUND_COLOR, WINDOW_TITLE
from activate_agility.core.paths import get_assets_dir, get_save_path
from activate_agility.core.save import load_game_status, save_game_status
from activate_agility.core.scene import (
    GameContext,
    Scene,
    SceneId,
    SceneTransition,
    WindowMetrics,
    fit_aspect_size,
    resolve_initial_windowed_size,
)
from activate_agility.core.win32_hook import (
    Win32WindowHook,
    is_window_maximized,
    position_borderless_window,
)
from activate_agility.entities.player import Player
from activate_agility.scenes.game.scene import GameScene
from activate_agility.scenes.gameover.scene import GameOverScene
from activate_agility.scenes.menu.scene import MenuScene
from activate_agility.scenes.options.scene import OptionsScene
from activate_agility.scenes.paused.scene import PausedScene
from activate_agility.ui.cursors import CursorSet
from activate_agility.ui.font import NumberFont
from activate_agility.ui.panel import RoomBackground


class SceneRouter:
    """Pure state-machine transition dispatcher (testable without a display)."""

    def __init__(self, scenes: dict[SceneId, Scene], initial: SceneId = SceneId.MENU) -> None:
        self.scenes = scenes
        self.current_id = initial
        self.current_scene = scenes[initial]
        self.current_scene.on_enter(SceneTransition(target=initial))

    def apply(self, transition: SceneTransition | None) -> None:
        """Switch to the target scene if ``transition`` is provided."""
        if transition is None:
            return
        self.current_id = transition.target
        self.current_scene = self.scenes[transition.target]
        self.current_scene.on_enter(transition)


class GameEngine:
    """Owns Pygame initialization, the single main loop, rendering, and shutdown."""

    STALL_PAUSE_THRESHOLD = 0.25
    AUTO_PAUSE_EVENTS = frozenset(
        {
            pygame.WINDOWMOVED,
            pygame.WINDOWFOCUSLOST,
            pygame.WINDOWMINIMIZED,
        }
    )

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)

        self.save_path = get_save_path()
        self.status = load_game_status(self.save_path)

        info = pygame.display.Info()
        monitor_size = (info.current_w, info.current_h)
        initial_windowed = resolve_initial_windowed_size(
            monitor_size,
            self.status.options_data.window_size,
        )
        self.metrics = WindowMetrics(
            monitor_size=monitor_size,
            fullscreen=self.status.options_data.fullscreen,
            last_windowed_size=initial_windowed,
            window_size=monitor_size if self.status.options_data.fullscreen else initial_windowed,
        )
        self.window = self._create_window_surface()
        self.display = pygame.Surface(self.metrics.virtual_rect.size)
        self.clock = pygame.time.Clock()
        pygame.mouse.set_visible(False)

        self.assets = AssetStore(get_assets_dir())
        sound_enabled = self.status.options_data.sound
        music_enabled = self.status.options_data.music

        self.ctx = GameContext(
            metrics=self.metrics,
            assets=self.assets,
            save_path=self.save_path,
            status=self.status,
            font=NumberFont(self.assets),
            background=RoomBackground(self.assets),
            player=Player(self.assets, self.metrics),
            cursors=CursorSet(self.assets, self.metrics),
            music=Music(self.assets, enabled=music_enabled),
            sound=Sound(self.assets, enabled=sound_enabled),
            countdown_audio=CountdownAudio(self.assets, enabled=sound_enabled),
            color_audio=SpecialColorAudioIdentifier(self.assets, enabled=sound_enabled),
            on_toggle_fullscreen=self.apply_fullscreen,
        )

        game_scene = GameScene(self.ctx)
        menu_scene = MenuScene(self.ctx)
        paused_scene = PausedScene(self.ctx)
        options_scene = OptionsScene(self.ctx)
        gameover_scene = GameOverScene(self.ctx)

        self.ctx.game_scene = game_scene
        self.ctx.menu_tiles = menu_scene.tiles
        self._options_scene = options_scene

        self.router = SceneRouter(
            {
                SceneId.MENU: menu_scene,
                SceneId.GAME: game_scene,
                SceneId.PAUSED: paused_scene,
                SceneId.OPTIONS: options_scene,
                SceneId.GAMEOVER: gameover_scene,
            },
            initial=SceneId.MENU,
        )

        self._window_hook = Win32WindowHook()
        self._install_window_hook()

    def _create_window_surface(self) -> pygame.Surface:
        if self.metrics.fullscreen:
            surface = pygame.display.set_mode(self.metrics.monitor_size, pygame.NOFRAME)
            wm_info = pygame.display.get_wm_info()
            position_borderless_window(
                wm_info.get("window"),
                self.metrics.monitor_size[0],
                self.metrics.monitor_size[1],
            )
            return surface
        return pygame.display.set_mode(self.metrics.window_size, pygame.RESIZABLE)

    def _install_window_hook(self) -> None:
        wm_info = pygame.display.get_wm_info()
        self._window_hook.install(
            wm_info.get("window"),
            self._pause_and_present_immediately,
            is_fullscreen=lambda: self.metrics.fullscreen,
        )

    def apply_fullscreen(self, enabled: bool) -> None:
        """Switch between borderless fullscreen and resizable 16:9 windowed mode."""
        if self.metrics.fullscreen == enabled:
            return
        if enabled:
            self.metrics.set_window_size(
                self.metrics.monitor_size[0],
                self.metrics.monitor_size[1],
                fullscreen=True,
            )
        else:
            target_w, target_h = self.metrics.last_windowed_size
            self.metrics.set_window_size(target_w, target_h, fullscreen=False)

        self.status.options_data.fullscreen = enabled
        self.status.options_data.window_size = self.metrics.last_windowed_size
        self._options_scene.toggle_buttons.buttons["fullscreen"].enabled = enabled
        self.window = self._create_window_surface()
        self._install_window_hook()
        self.metrics.update_delta_time()

    def _handle_resize(self, width: int, height: int) -> None:
        if self.metrics.fullscreen:
            return
        hwnd = pygame.display.get_wm_info().get("window")
        if is_window_maximized(hwnd):
            self.metrics.set_window_size(width, height, fullscreen=False, maximized=True)
            self.metrics.update_delta_time()
            self._auto_pause_if_playing()
            return
        snapped_w, snapped_h = fit_aspect_size(width, height)
        self.metrics.set_window_size(snapped_w, snapped_h, fullscreen=False)
        self.status.options_data.window_size = (snapped_w, snapped_h)
        if snapped_w != width or snapped_h != height:
            self.window = pygame.display.set_mode((snapped_w, snapped_h), pygame.RESIZABLE)
            self._install_window_hook()
        self.metrics.update_delta_time()
        self._auto_pause_if_playing()

    def _auto_pause_if_playing(self) -> None:
        if self.router.current_id is SceneId.GAME:
            self.ctx.sound.play_pause()
            self.router.apply(SceneTransition(target=SceneId.PAUSED, origin=SceneId.GAME))

    def _pause_and_present_immediately(self) -> None:
        """Pause and render PausedScene immediately before Windows enters a modal drag loop."""
        if self.router.current_id is SceneId.GAME:
            self.ctx.sound.play_pause()
            self.router.apply(
                SceneTransition(
                    target=SceneId.PAUSED,
                    origin=SceneId.GAME,
                    skip_animation=True,
                )
            )
            self._render_frame()

    def run(self) -> None:
        """Execute the main event/update/render loop until quit."""
        running = True
        try:
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        break
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                        self.apply_fullscreen(not self.metrics.fullscreen)
                        continue
                    if event.type == pygame.VIDEORESIZE:
                        self._handle_resize(event.w, event.h)
                        continue
                    if event.type in self.AUTO_PAUSE_EVENTS:
                        self._auto_pause_if_playing()
                        continue
                    transition = self.router.current_scene.handle_event(event)
                    self.router.apply(transition)

                if not running:
                    break

                self.metrics.update_delta_time()
                if self.metrics.raw_dt >= self.STALL_PAUSE_THRESHOLD:
                    self._auto_pause_if_playing()

                transition = self.router.current_scene.update()
                self.router.apply(transition)

                self._render_frame()
                self.clock.tick(self.metrics.framerate)
        finally:
            self._window_hook.uninstall()
            self.persist_status()
            pygame.quit()

    def persist_status(self) -> None:
        """Save current high score and options to the OS user data directory."""
        self.status.options_data.fullscreen = self.metrics.fullscreen
        self.status.options_data.window_size = self.metrics.last_windowed_size
        if self.ctx.game_scene is not None:
            self.status.highscore = max(self.status.highscore, self.ctx.game_scene.highscore_value)
        save_game_status(self.status, self.save_path)

    def _render_frame(self) -> None:
        self.display.fill(BACKGROUND_COLOR)
        self.ctx.background.draw_walls(self.display)
        self.router.current_scene.draw(self.display)
        self.router.current_scene.draw_cursor(self.display)

        self.window.fill(BACKGROUND_COLOR)
        scaled = pygame.transform.scale(self.display, self.metrics.viewport_rect.size)
        self.window.blit(scaled, self.metrics.viewport_rect.topleft)
        pygame.display.update()
