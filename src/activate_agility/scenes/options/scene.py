"""Options modal scene and its drop-down reveal animation."""

from collections.abc import Mapping

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.scene import GameContext, Scene, SceneId, SceneTransition
from activate_agility.ui.animation import AnimatedTitle, DropDownStep, normalize_positions
from activate_agility.ui.buttons import ButtonGroup, ToggleButtonGroup, ToggleButtonState
from activate_agility.ui.palettes import DEFAULT_HOVER_PALETTE
from activate_agility.ui.panel import PanelBackground
from activate_agility.utils.sprites import clip_sheet_x, clip_sheet_y

OPTIONS_CONFIG_PATH = "images/scenes/options/options.json"


class OptionsDropDown:
    """Slide-in drop-down reveal animation for the options panel."""

    def __init__(
        self,
        assets: AssetStore,
        toggle_buttons: Mapping[str, ToggleButtonState],
    ) -> None:
        options_data = assets.load_json(OPTIONS_CONFIG_PATH)
        self.dropdown_image = assets.load_image("images/scenes/options/drop_down.png")
        self.dropdown_positions = normalize_positions(
            options_data["dropdown_positions"]["background"]
        )
        self.toggle_images = {
            name: button.current_image() for name, button in toggle_buttons.items()
        }
        self.toggle_positions = {
            name: normalize_positions(pos_list)
            for name, pos_list in options_data["dropdown_positions"]["toggleable_buttons"].items()
        }
        self.step = DropDownStep(frame_limit=7)

    @property
    def active(self) -> bool:
        return self.step.active

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        frame = self.step.current_frame(delta_time)
        bg_pos = self.dropdown_positions[frame]
        if bg_pos is not None:
            display.blit(self.dropdown_image, bg_pos)

        for name, img in self.toggle_images.items():
            pos = self.toggle_positions[name][frame]
            if pos is not None:
                display.blit(img, pos)
        self.step.advance()


class OptionsScene(Scene):
    """Options modal managing fullscreen (persisted), music, and sound toggles."""

    def __init__(self, ctx: GameContext) -> None:
        super().__init__(ctx)
        wd, ht = ctx.metrics.virtual_rect.size
        self.overlay = pygame.Surface((wd // 3, ht // 3), pygame.SRCALPHA)
        self.rect = self.overlay.get_rect()

        options_data = ctx.assets.load_json(OPTIONS_CONFIG_PATH)
        self.background = PanelBackground(
            ctx.assets.load_image("images/scenes/options/background.png"),
            options_data["background_position"],
        )
        self.title = AnimatedTitle(
            ctx.assets.load_image("images/scenes/options/title_animation.png"),
            options_data["title_position"],
            scale=2,
            frame_base=5,
        )
        self.redirect_buttons = ButtonGroup(
            clip_sheet_x(ctx.assets.load_image("images/scenes/options/redirect_buttons.png")),
            order=("back", "play", "menu"),
            positions=options_data["buttons_position"],
            hover_palette=DEFAULT_HOVER_PALETTE,
            window_enlarge=ctx.metrics.enlarge,
            panel_scale=3,
            screen_to_virtual=ctx.metrics.screen_to_virtual,
        )
        self.toggle_buttons = ToggleButtonGroup(
            clip_sheet_y(ctx.assets.load_image("images/scenes/options/toggleable_buttons.png")),
            order=("fullscreen", "music", "sound"),
            positions=options_data["buttons_position"],
            initial_states=ctx.status.options_data.as_dict(),
            window_enlarge=ctx.metrics.enlarge,
            panel_scale=3,
            screen_to_virtual=ctx.metrics.screen_to_virtual,
        )
        self.origin: SceneId = SceneId.MENU
        self.dropdown: OptionsDropDown | None = None

    def on_enter(self, transition: SceneTransition) -> None:
        if transition.origin is not None:
            self.origin = transition.origin
        self.dropdown = OptionsDropDown(self.ctx.assets, self.toggle_buttons.buttons)

    def handle_event(self, event: pygame.event.Event) -> SceneTransition | None:
        if event.type == pygame.MOUSEMOTION:
            self.redirect_buttons.handle_hover()
            self.toggle_buttons.handle_hover()
            return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            redirect = self.redirect_buttons.handle_click(self.ctx.sound)
            if redirect is not None:
                return self._route_redirect(redirect)

            toggled = self.toggle_buttons.handle_click(self.ctx.sound)
            if toggled is not None:
                self._apply_toggle(toggled)

        return None

    def _route_redirect(self, button_name: str) -> SceneTransition:
        if button_name == "back":
            if self.origin == SceneId.PAUSED:
                return SceneTransition(target=SceneId.PAUSED, origin=SceneId.OPTIONS)
            if self.origin == SceneId.GAMEOVER:
                return SceneTransition(target=SceneId.GAMEOVER, origin=SceneId.OPTIONS)
            return SceneTransition(target=SceneId.MENU, origin=SceneId.OPTIONS, reset_game=True)

        if button_name == "menu":
            return SceneTransition(target=SceneId.MENU, origin=SceneId.OPTIONS, reset_game=True)

        # play
        if self.origin == SceneId.PAUSED:
            return SceneTransition(target=SceneId.GAME, origin=SceneId.OPTIONS, resume_game=True)
        return SceneTransition(target=SceneId.GAME, origin=SceneId.OPTIONS, reset_game=True)

    def _apply_toggle(self, name: str) -> None:
        enabled = self.toggle_buttons.buttons[name].enabled
        setattr(self.ctx.status.options_data, name, enabled)
        if name == "fullscreen":
            if self.ctx.on_toggle_fullscreen is not None:
                self.ctx.on_toggle_fullscreen(enabled)
        elif name == "music":
            self.ctx.music.set_enabled(enabled)
        elif name == "sound":
            self.ctx.sound.set_enabled(enabled)
            self.ctx.countdown_audio.set_enabled(enabled)
            self.ctx.color_audio.set_enabled(enabled)

    def update(self) -> SceneTransition | None:
        self.ctx.cursors.update_basic()
        return None

    def draw(self, display: pygame.Surface) -> None:
        dt = self.ctx.metrics.delta_time
        self.overlay.fill((0, 0, 0, 0))

        if self.origin == SceneId.MENU and self.ctx.menu_tiles is not None:
            self.ctx.menu_tiles.draw(display, dt)
        elif self.origin == SceneId.PAUSED and self.ctx.pause_tiles is not None:
            self.ctx.pause_tiles.draw(display, dt)
        elif self.origin == SceneId.GAMEOVER and self.ctx.game_scene is not None:
            self.ctx.game_scene.tiles.draw(display)

        self.ctx.player.draw(display)

        if self.dropdown is not None and self.dropdown.active:
            self.dropdown.draw(self.overlay, dt)
        else:
            self.background.draw(self.overlay)
            self.title.draw(self.overlay, dt)
            self.redirect_buttons.draw(self.overlay)
            self.toggle_buttons.draw(self.overlay)

        scaled = pygame.transform.scale(self.overlay, display.get_size())
        display.blit(scaled, self.rect)
