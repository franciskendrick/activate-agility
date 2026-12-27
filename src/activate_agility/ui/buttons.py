"""Reusable hoverable and toggleable pixel-art button groups."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import pygame

from activate_agility.audio.sound import Sound
from activate_agility.ui.palettes import TOGGLE_PALETTES
from activate_agility.utils.color import ColorRGB, palette_swap


@dataclass
class ButtonState:
    """Single clickable button with hover image and scaled hitboxes."""

    is_hovered: bool
    orig_img: pygame.Surface
    hover_img: pygame.Surface
    rect: pygame.Rect
    hitbox: pygame.Rect
    virtual_hitbox: pygame.Rect


@dataclass
class ToggleButtonState:
    """Toggleable button with on/off and hover/up image variants."""

    is_hovered: bool
    enabled: bool
    images: dict[str, dict[str, pygame.Surface]]
    rect: pygame.Rect
    hitbox: pygame.Rect
    virtual_hitbox: pygame.Rect

    def current_image(self) -> pygame.Surface:
        toggle_key = "on" if self.enabled else "off"
        hover_key = "hover" if self.is_hovered else "up"
        return self.images[toggle_key][hover_key]


class ButtonGroup:
    """Manages drawing, hover tracking, and click detection for a group of buttons."""

    def __init__(
        self,
        images: Sequence[pygame.Surface],
        order: Sequence[str],
        positions: Mapping[str, Sequence[int]],
        hover_palette: Mapping[ColorRGB, ColorRGB],
        *,
        window_enlarge: float,
        panel_scale: int = 3,
        draw_scale: int = 1,
        screen_to_virtual: Callable[[tuple[float, float]], tuple[float, float]] | None = None,
    ) -> None:
        self._screen_to_virtual = screen_to_virtual
        hitbox_scale = panel_scale * window_enlarge
        self.buttons: dict[str, ButtonState] = {}

        for name, raw_img in zip(order, images, strict=True):
            hover_img = palette_swap(raw_img.convert(), hover_palette)
            rect = pygame.Rect(positions[name], raw_img.get_rect().size)
            hitbox = pygame.Rect(
                rect.x * hitbox_scale,
                rect.y * hitbox_scale,
                rect.width * draw_scale * hitbox_scale,
                rect.height * draw_scale * hitbox_scale,
            )
            virtual_hitbox = pygame.Rect(
                rect.x * panel_scale,
                rect.y * panel_scale,
                rect.width * draw_scale * panel_scale,
                rect.height * draw_scale * panel_scale,
            )

            if draw_scale != 1:
                wd, ht = raw_img.get_size()
                size = (wd * draw_scale, ht * draw_scale)
                orig_img = pygame.transform.scale(raw_img, size)
                hover_img = pygame.transform.scale(hover_img, size)
            else:
                orig_img = raw_img

            self.buttons[name] = ButtonState(
                is_hovered=False,
                orig_img=orig_img,
                hover_img=hover_img,
                rect=rect,
                hitbox=hitbox,
                virtual_hitbox=virtual_hitbox,
            )

    def _hit_test(self, button: ButtonState, pos: tuple[int, int]) -> bool:
        if self._screen_to_virtual is not None:
            return button.virtual_hitbox.collidepoint(self._screen_to_virtual(pos))
        return button.hitbox.collidepoint(pos)

    def draw(self, display: pygame.Surface) -> None:
        for button in self.buttons.values():
            img = button.hover_img if button.is_hovered else button.orig_img
            display.blit(img, button.rect)

    def handle_click(
        self,
        sound: Sound,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        pos = pygame.mouse.get_pos() if mouse_pos is None else mouse_pos
        for name, button in self.buttons.items():
            if self._hit_test(button, pos):
                sound.play_button_click()
                return name
        return None

    def handle_hover(self, mouse_pos: tuple[int, int] | None = None) -> None:
        pos = pygame.mouse.get_pos() if mouse_pos is None else mouse_pos
        for button in self.buttons.values():
            button.is_hovered = self._hit_test(button, pos)


class ToggleButtonGroup:
    """Manages drawing, hover tracking, and toggling for option buttons."""

    def __init__(
        self,
        images: Sequence[pygame.Surface],
        order: Sequence[str],
        positions: Mapping[str, Sequence[int]],
        initial_states: Mapping[str, bool],
        *,
        window_enlarge: float,
        panel_scale: int = 3,
        screen_to_virtual: Callable[[tuple[float, float]], tuple[float, float]] | None = None,
    ) -> None:
        self._screen_to_virtual = screen_to_virtual
        hitbox_scale = panel_scale * window_enlarge
        self.buttons: dict[str, ToggleButtonState] = {}

        for name, raw_img in zip(order, images, strict=True):
            swapped: dict[str, dict[str, pygame.Surface]] = {}
            for toggle_state, palettes in TOGGLE_PALETTES.items():
                swapped[toggle_state] = {
                    state: palette_swap(raw_img.convert(), palette)
                    for state, palette in palettes.items()
                }
            swapped["on"]["up"] = raw_img

            rect = pygame.Rect(positions[name], raw_img.get_rect().size)
            hitbox = pygame.Rect(
                rect.x * hitbox_scale,
                rect.y * hitbox_scale,
                rect.width * hitbox_scale,
                rect.height * hitbox_scale,
            )
            virtual_hitbox = pygame.Rect(
                rect.x * panel_scale,
                rect.y * panel_scale,
                rect.width * panel_scale,
                rect.height * panel_scale,
            )

            self.buttons[name] = ToggleButtonState(
                is_hovered=False,
                enabled=bool(initial_states[name]),
                images=swapped,
                rect=rect,
                hitbox=hitbox,
                virtual_hitbox=virtual_hitbox,
            )

    def _hit_test(self, button: ToggleButtonState, pos: tuple[int, int]) -> bool:
        if self._screen_to_virtual is not None:
            return button.virtual_hitbox.collidepoint(self._screen_to_virtual(pos))
        return button.hitbox.collidepoint(pos)

    def draw(self, display: pygame.Surface) -> None:
        for button in self.buttons.values():
            display.blit(button.current_image(), button.rect)

    def handle_click(
        self,
        sound: Sound,
        mouse_pos: tuple[int, int] | None = None,
    ) -> str | None:
        pos = pygame.mouse.get_pos() if mouse_pos is None else mouse_pos
        for name, button in self.buttons.items():
            if self._hit_test(button, pos):
                sound.play_button_click()
                button.enabled = not button.enabled
                return name
        return None

    def handle_hover(self, mouse_pos: tuple[int, int] | None = None) -> None:
        pos = pygame.mouse.get_pos() if mouse_pos is None else mouse_pos
        for button in self.buttons.values():
            button.is_hovered = self._hit_test(button, pos)
