"""Main non-recursive game engine and scene state machine."""

from __future__ import annotations

import pygame

from activate_agility.audio import CountdownAudio, Music, Sound, SpecialColorAudioIdentifier
from activate_agility.core.assets import AssetStore
from activate_agility.core.config import BACKGROUND_COLOR, WINDOW_TITLE
from activate_agility.core.paths import get_assets_dir, get_save_path
from activate_agility.core.save import load_game_status, save_game_status
from activate_agility.core.scene import GameContext, Scene, SceneId, SceneTransition, WindowMetrics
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

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)

        info = pygame.display.Info()
        self.metrics = WindowMetrics(monitor_size=(info.current_w, info.current_h))
        self.window = pygame.display.set_mode(self.metrics.window_size, 32)
        self.display = pygame.Surface(self.metrics.virtual_rect.size)
        self.clock = pygame.time.Clock()
        pygame.mouse.set_visible(False)

        self.assets = AssetStore(get_assets_dir())
        self.save_path = get_save_path()
        self.status = load_game_status(self.save_path)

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
        )

        game_scene = GameScene(self.ctx)
        menu_scene = MenuScene(self.ctx)
        paused_scene = PausedScene(self.ctx)
        options_scene = OptionsScene(self.ctx)
        gameover_scene = GameOverScene(self.ctx)

        self.ctx.game_scene = game_scene
        self.ctx.menu_tiles = menu_scene.tiles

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

    def run(self) -> None:
        """Execute the main event/update/render loop until quit."""
        running = True
        try:
            while running:
                self.metrics.update_delta_time()

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        break
                    transition = self.router.current_scene.handle_event(event)
                    self.router.apply(transition)

                if not running:
                    break

                transition = self.router.current_scene.update()
                self.router.apply(transition)

                self._render_frame()
                self.clock.tick(self.metrics.framerate)
        finally:
            self.persist_status()
            pygame.quit()

    def persist_status(self) -> None:
        """Save current high score and options to the OS user data directory."""
        if self.ctx.game_scene is not None:
            self.status.highscore = max(self.status.highscore, self.ctx.game_scene.highscore_value)
        save_game_status(self.status, self.save_path)

    def _render_frame(self) -> None:
        self.display.fill(BACKGROUND_COLOR)
        self.ctx.background.draw_walls(self.display)
        self.router.current_scene.draw(self.display)
        self.router.current_scene.draw_cursor(self.display)

        scaled = pygame.transform.scale(self.display, self.metrics.window_size)
        self.window.blit(scaled, (0, 0))
        pygame.display.update()
