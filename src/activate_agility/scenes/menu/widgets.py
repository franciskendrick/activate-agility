"""Menu scene animated background tiles, title, and drop-down widgets."""

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.timing import frame_multiplier
from activate_agility.ui.animation import AnimatedTitle, DropDownStep, normalize_positions
from activate_agility.utils.sprites import clip_sheet_y

MENU_CONFIG_PATH = "images/scenes/menu/menu.json"
MENU_TILES_DIR = "images/scenes/menu/tiles"


class MenuTiles:
    """Cycles through sorted pre-rendered tile animation sequences on the menu."""

    def __init__(self, assets: AssetStore) -> None:
        menu_data = assets.load_json(MENU_CONFIG_PATH)
        self.position = menu_data["tiles_position"]
        self.animation_idx = 0
        self.frame_idx = 0
        self.animations: list[list[pygame.Surface]] = []

        for anim_dir in assets.list_sorted_dirs(MENU_TILES_DIR):
            rel_dir = f"{MENU_TILES_DIR}/{anim_dir}"
            frames = [
                assets.load_image(f"{rel_dir}/{frame_name}")
                for frame_name in assets.list_sorted_files(rel_dir)
            ]
            if frames:
                self.animations.append(frames)

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        animation = self.animations[self.animation_idx]
        multiplier = frame_multiplier(delta_time, 3)

        if self.frame_idx >= len(animation) * multiplier:
            self.frame_idx = 0
            self.animation_idx = (self.animation_idx + 1) % len(self.animations)
            animation = self.animations[self.animation_idx]

        display.blit(animation[self.frame_idx // multiplier], self.position)
        self.frame_idx += 1


class MenuTitle:
    """Renders the static title board behind the looping title animation."""

    def __init__(self, assets: AssetStore) -> None:
        menu_data = assets.load_json(MENU_CONFIG_PATH)
        board_img = assets.load_image("images/scenes/menu/title_background.png")
        self.board = (board_img, pygame.Rect(menu_data["board_position"], board_img.get_size()))
        self.animation = AnimatedTitle(
            assets.load_image("images/scenes/menu/title_animation.png"),
            menu_data["title_position"],
            scale=3,
            frame_base=5,
        )

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        display.blit(*self.board)
        self.animation.draw(display, delta_time)


class MenuDropDown:
    """Slide-in drop-down reveal animation for the main menu window."""

    def __init__(self, assets: AssetStore) -> None:
        menu_data = assets.load_json(MENU_CONFIG_PATH)
        title_img, buttons_img = clip_sheet_y(assets.load_image("images/scenes/menu/drop_down.png"))
        self.title_image = title_img
        self.buttons_image = buttons_img
        self.title_positions = normalize_positions(menu_data["dropdown_positions"]["title"])
        self.buttons_positions = normalize_positions(menu_data["dropdown_positions"]["buttons"])
        self.step = DropDownStep(frame_limit=9)

    @property
    def active(self) -> bool:
        return self.step.active

    def draw(self, display: pygame.Surface, delta_time: float) -> None:
        frame = self.step.current_frame(delta_time)
        title_pos = self.title_positions[frame]
        buttons_pos = self.buttons_positions[frame]
        if title_pos is not None:
            display.blit(self.title_image, title_pos)
        if buttons_pos is not None:
            display.blit(self.buttons_image, buttons_pos)
        self.step.advance()
