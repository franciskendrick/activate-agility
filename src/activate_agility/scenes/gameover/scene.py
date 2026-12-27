"""Game-over modal scene."""

import time

import pygame

from activate_agility.core.scene import GameContext, Scene, SceneId, SceneTransition
from activate_agility.scenes.gameover.status import (
    GAMEOVER_CONFIG_PATH,
    GameOverDropDown,
    GameOverStatus,
)
from activate_agility.ui.animation import AnimatedTitle
from activate_agility.ui.buttons import ButtonGroup
from activate_agility.ui.palettes import DEFAULT_HOVER_PALETTE
from activate_agility.ui.panel import PanelBackground
from activate_agility.utils.sprites import clip_sheet_x


class GameOverScene(Scene):
    """Modal displayed when player health reaches zero."""

    def __init__(self, ctx: GameContext) -> None:
        super().__init__(ctx)
        wd, ht = ctx.metrics.virtual_rect.size
        self.overlay = pygame.Surface((wd // 3, ht // 3), pygame.SRCALPHA)
        self.rect = self.overlay.get_rect()

        gameover_data = ctx.assets.load_json(GAMEOVER_CONFIG_PATH)
        self.background = PanelBackground(
            ctx.assets.load_image("images/scenes/gameover/background.png"),
            gameover_data["background_position"],
        )
        self.title = AnimatedTitle(
            ctx.assets.load_image("images/scenes/gameover/title_animation.png"),
            gameover_data["title_position"],
            scale=2,
            frame_base=5,
        )
        self.buttons = ButtonGroup(
            clip_sheet_x(ctx.assets.load_image("images/scenes/gameover/buttons.png")),
            order=("play", "options", "menu"),
            positions=gameover_data["buttons_position"],
            hover_palette=DEFAULT_HOVER_PALETTE,
            window_enlarge=ctx.metrics.enlarge,
            panel_scale=3,
            screen_to_virtual=ctx.metrics.screen_to_virtual,
        )
        self.status: GameOverStatus | None = None
        self.dropdown: GameOverDropDown | None = None

    def on_enter(self, transition: SceneTransition) -> None:
        self.ctx.player.state = "standing"
        game = self.ctx.game_scene
        score = game.score.value if game else 0
        highscore = game.highscore.value if game else self.ctx.status.highscore
        elapsed = (time.perf_counter() - game.start_of_session) if game else 0.0

        self.status = GameOverStatus(self.ctx.assets, self.ctx.font, score, highscore, elapsed)
        self.dropdown = GameOverDropDown(self.ctx.assets, self.ctx.font, self.status)

    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        if event.type == pygame.MOUSEMOTION:
            self.buttons.handle_hover()
            return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pressed = self.buttons.handle_click(self.ctx.sound)
            if pressed == "play":
                return SceneTransition(
                    target=SceneId.GAME, origin=SceneId.GAMEOVER, reset_game=True
                )
            if pressed == "options":
                return SceneTransition(target=SceneId.OPTIONS, origin=SceneId.GAMEOVER)
            if pressed == "menu":
                return SceneTransition(
                    target=SceneId.MENU, origin=SceneId.GAMEOVER, reset_game=True
                )

        return None

    def update(self) -> SceneTransition | None:
        self.ctx.cursors.update_basic()
        return None

    def draw(self, display: pygame.Surface) -> None:
        dt = self.ctx.metrics.delta_time
        self.overlay.fill((0, 0, 0, 0))

        if self.ctx.game_scene is not None:
            self.ctx.game_scene.tiles.draw(display)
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
