"""Main menu scene."""

import pygame

from activate_agility.core.scene import GameContext, Scene, SceneId, SceneTransition
from activate_agility.scenes.menu.widgets import (
    MENU_CONFIG_PATH,
    MenuDropDown,
    MenuTiles,
    MenuTitle,
)
from activate_agility.ui.buttons import ButtonGroup
from activate_agility.ui.palettes import MENU_HOVER_PALETTE
from activate_agility.utils.sprites import clip_sheet_y


class MenuScene(Scene):
    """Entry scene with animated background tiles, title, Play, and Options buttons."""

    def __init__(self, ctx: GameContext) -> None:
        super().__init__(ctx)
        wd, ht = ctx.metrics.virtual_rect.size
        self.overlay = pygame.Surface((wd // 2, ht // 2), pygame.SRCALPHA)
        self.rect = self.overlay.get_rect()

        menu_data = ctx.assets.load_json(MENU_CONFIG_PATH)
        self.tiles = MenuTiles(ctx.assets)
        self.title = MenuTitle(ctx.assets)
        self.buttons = ButtonGroup(
            clip_sheet_y(ctx.assets.load_image("images/scenes/menu/buttons.png")),
            order=("play", "options"),
            positions=menu_data["buttons_position"],
            hover_palette=MENU_HOVER_PALETTE,
            window_enlarge=ctx.metrics.enlarge,
            panel_scale=2,
            draw_scale=2,
            screen_to_virtual=ctx.metrics.screen_to_virtual,
        )
        self.dropdown = MenuDropDown(ctx.assets)

    def on_enter(self, transition: SceneTransition) -> None:
        if transition.reset_game and self.ctx.game_scene is not None:
            self.ctx.game_scene.init_new_game()
        self.dropdown = MenuDropDown(self.ctx.assets)

    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        if event.type == pygame.MOUSEMOTION:
            self.buttons.handle_hover()
            return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pressed = self.buttons.handle_click(self.ctx.sound)
            if pressed == "play":
                return SceneTransition(target=SceneId.GAME, origin=SceneId.MENU, reset_game=True)
            if pressed == "options":
                return SceneTransition(target=SceneId.OPTIONS, origin=SceneId.MENU)

        return None

    def update(self) -> SceneTransition | None:
        self.ctx.cursors.update_basic()
        return None

    def draw(self, display: pygame.Surface) -> None:
        dt = self.ctx.metrics.delta_time
        self.overlay.fill((0, 0, 0, 0))
        self.tiles.draw(display, dt)
        self.ctx.player.draw(display)

        if self.dropdown.active:
            self.dropdown.draw(self.overlay, dt)
        else:
            self.title.draw(self.overlay, dt)
            self.buttons.draw(self.overlay)

        scaled = pygame.transform.scale(self.overlay, display.get_size())
        display.blit(scaled, self.rect)
