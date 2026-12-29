"""Paused modal scene."""

import pygame

from activate_agility.core.scene import GameContext, Scene, SceneId, SceneTransition
from activate_agility.scenes.paused.widgets import (
    PAUSED_CONFIG_PATH,
    PauseDropDown,
    PauseStatus,
    PauseTiles,
)
from activate_agility.ui.animation import AnimatedTitle
from activate_agility.ui.buttons import ButtonGroup
from activate_agility.ui.palettes import DEFAULT_HOVER_PALETTE
from activate_agility.ui.panel import PanelBackground
from activate_agility.utils.sprites import clip_sheet_x


class PausedScene(Scene):
    """Pause modal displaying score summary and Play/Restart/Options/Menu actions."""

    def __init__(self, ctx: GameContext) -> None:
        super().__init__(ctx)
        wd, ht = ctx.metrics.virtual_rect.size
        self.overlay = pygame.Surface((wd // 3, ht // 3), pygame.SRCALPHA)
        self.rect = self.overlay.get_rect()

        paused_data = ctx.assets.load_json(PAUSED_CONFIG_PATH)
        self.background = PanelBackground(
            ctx.assets.load_image("images/scenes/paused/background.png"),
            paused_data["background_position"],
        )
        self.title = AnimatedTitle(
            ctx.assets.load_image("images/scenes/paused/title_animation.png"),
            paused_data["title_position"],
            scale=2,
            frame_base=5,
        )
        self.buttons = ButtonGroup(
            clip_sheet_x(ctx.assets.load_image("images/scenes/paused/buttons.png")),
            order=("play", "restart", "options", "menu"),
            positions=paused_data["buttons_position"],
            hover_palette=DEFAULT_HOVER_PALETTE,
            window_enlarge=ctx.metrics.enlarge,
            panel_scale=3,
            screen_to_virtual=ctx.metrics.screen_to_virtual,
        )
        self.status: PauseStatus | None = None
        self.dropdown: PauseDropDown | None = None
        self.tiles = PauseTiles(ctx.assets)
        ctx.pause_tiles = self.tiles

    def on_enter(self, transition: SceneTransition) -> None:
        if transition.origin == SceneId.GAME and self.ctx.game_scene is not None:
            self.ctx.game_scene.pause_timers()
        self.ctx.player.state = "standing"
        score = self.ctx.game_scene.score.value if self.ctx.game_scene else 0
        highscore = (
            self.ctx.game_scene.highscore.value
            if self.ctx.game_scene
            else self.ctx.status.highscore
        )

        self.status = PauseStatus(self.ctx.assets, self.ctx.font, score, highscore)
        if transition.skip_animation:
            self.dropdown = None
        else:
            self.dropdown = PauseDropDown(
                self.ctx.assets,
                self.ctx.font,
                self.status.score_text,
                self.status.highscore_text,
            )
        if transition.origin != SceneId.OPTIONS:
            self.tiles = PauseTiles(self.ctx.assets)
            self.ctx.pause_tiles = self.tiles
        if transition.skip_animation:
            self.tiles.finish()

    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return SceneTransition(target=SceneId.GAME, origin=SceneId.PAUSED, resume_game=True)

        if event.type == pygame.MOUSEMOTION:
            self.buttons.handle_hover()
            return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pressed = self.buttons.handle_click(self.ctx.sound)
            if pressed == "play":
                return SceneTransition(target=SceneId.GAME, origin=SceneId.PAUSED, resume_game=True)
            if pressed == "restart":
                return SceneTransition(target=SceneId.GAME, origin=SceneId.PAUSED, reset_game=True)
            if pressed == "options":
                return SceneTransition(target=SceneId.OPTIONS, origin=SceneId.PAUSED)
            if pressed == "menu":
                return SceneTransition(target=SceneId.MENU, origin=SceneId.PAUSED, reset_game=True)

        return None

    def update(self) -> SceneTransition | None:
        self.ctx.cursors.update_basic()
        return None

    def draw(self, display: pygame.Surface) -> None:
        dt = self.ctx.metrics.delta_time
        self.overlay.fill((0, 0, 0, 0))

        if self.ctx.game_scene is not None:
            self.ctx.game_scene.tiles.draw(display)
        self.tiles.draw(display, dt)
        self.ctx.player.draw(display)

        if self.dropdown is not None and self.dropdown.active:
            self.dropdown.draw(self.overlay, dt)
        else:
            self.background.draw(self.overlay)
            self.title.draw(self.overlay, dt)
            if self.status is not None:
                self.status.draw(self.overlay)
            self.buttons.draw(self.overlay)

        scaled = pygame.transform.scale(self.overlay, display.get_size())
        display.blit(scaled, self.rect)
