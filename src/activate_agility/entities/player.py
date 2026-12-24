"""Playable character entity: movement, stamina, collision, and teleportation."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import pygame

from activate_agility.core.assets import AssetStore
from activate_agility.core.config import INITIAL_PLAYER_STATS, MAX_PLAYER_STATS
from activate_agility.core.timing import frame_multiplier
from activate_agility.entities.teleport_particles import TeleportationParticles
from activate_agility.entities.teleport_size import TeleportSizeDecrease
from activate_agility.utils.collision import edge_collision
from activate_agility.utils.sprites import clip_sheet_x, separate_sets_y

if TYPE_CHECKING:
    from activate_agility.audio.sound import Sound
    from activate_agility.core.scene import WindowMetrics

PLAYER_CONFIG_PATH = "images/player/player.json"
IDLE_SHEET_PATH = "images/player/idle.png"
MOVING_SHEET_PATH = "images/player/moving.png"


class Player:
    """Manages player sprites, movement, stats, tile checks, and teleport skill."""

    def __init__(self, assets: AssetStore, metrics: WindowMetrics) -> None:
        self.assets = assets
        self.metrics = metrics
        self._data = assets.load_json(PLAYER_CONFIG_PATH)

        self.images = self._load_images()
        self.idx = 0
        self.maximum_stats = dict(MAX_PLAYER_STATS)

        self.walk_vel = 2
        self.sprint_vel = 4
        self.state = "standing"
        self.direction = "down"

        now = time.perf_counter()
        self.last_sprint = now
        self.sprint_stamina_degenerate_ms = 125
        self.last_walk = now
        self.walk_stamina_degenerate_ms = 800
        self.stamina_regenerate_ms = 1000

        self.t_particles = TeleportationParticles(assets, metrics)
        self.t_sizedecrease = TeleportSizeDecrease(assets, metrics)

        self.init_rect()
        self.init_hitbox()
        self.init_teleportation()
        self.init_winning_state()
        self.init_status()

    def _load_images(self) -> dict[str, dict[str, list[pygame.Surface]]]:
        directions = self._data["direction_order"]
        idle_rows = separate_sets_y(self.assets.load_image(IDLE_SHEET_PATH), (255, 0, 0))
        moving_rows = separate_sets_y(self.assets.load_image(MOVING_SHEET_PATH), (255, 0, 0))

        idle = {name: clip_sheet_x(row) for name, row in zip(directions, idle_rows, strict=False)}
        walking: dict[str, list[pygame.Surface]] = {}
        sprinting: dict[str, list[pygame.Surface]] = {}
        for name, row in zip(directions, moving_rows, strict=False):
            sprites = clip_sheet_x(row)
            walking[name] = [sprites[i] for i in self._data["walk_index_order"]]
            sprinting[name] = [sprites[i] for i in self._data["sprint_index_order"]]

        return {
            "standing": idle,
            "walking": walking,
            "sprinting": sprinting,
        }

    def init_rect(self) -> None:
        size = self.images[self.state][self.direction][0].get_rect().size
        self.rect = pygame.Rect(self._data["starting_position"], size)

    def init_hitbox(self) -> None:
        pos = self.get_hitbox_pos_from_rect()
        self.hitbox = pygame.Rect(pos, self._data["hitbox_size"])

    def init_teleportation(self) -> None:
        self.t_particles.reset()
        self.t_sizedecrease.reset()
        self.destination_position: tuple[int, int] | None = None
        self.start_sizedecrease = False
        self.start_sizeincrease = False
        self.disapparition_played = False
        self.apparition_played = False
        self.is_teleporting = False

    def init_winning_state(self) -> None:
        self.on_special_tile = False

    def init_status(self) -> None:
        self.stats = dict(INITIAL_PLAYER_STATS)

    def reset_for_new_game(self) -> None:
        self.reset_state_direction()
        self.init_rect()
        self.init_hitbox()
        self.init_teleportation()
        self.init_winning_state()
        self.init_status()

    def reset_state_direction(self) -> None:
        self.direction = "down"
        self.state = "standing"

    def draw(self, display: pygame.Surface) -> None:
        images = self.images[self.state][self.direction]
        multiplier = frame_multiplier(self.metrics.delta_time, 5)
        if self.idx >= len(images) * multiplier:
            self.idx = 0

        if not self.start_sizedecrease:
            display.blit(images[self.idx // multiplier], self.rect)

        if self.is_teleporting:
            if self.start_sizedecrease:
                self.t_sizedecrease.draw_disapparition(display, self.direction)
            if self.start_sizeincrease:
                self.t_sizedecrease.draw_apparition(display, self.direction)
            self.t_particles.draw_disapparition(display)
            self.t_particles.draw_apparition(display)

        self.idx += 1

    def update(
        self,
        special_tile_rects: list[pygame.Rect],
        time_remaining: int,
        sound: Sound,
    ) -> None:
        if self.is_teleporting:
            self.state = "standing"
        else:
            self._update_movement()
        self._check_special_tile_collision(special_tile_rects, time_remaining)
        self._update_teleportation(sound)

    def _update_movement(self) -> None:
        keys = pygame.key.get_pressed()

        if not (keys[pygame.K_a] or keys[pygame.K_d] or keys[pygame.K_w] or keys[pygame.K_s]):
            self.state = "standing"

        if self.stats["stamina"] > 0:
            velocity = self.sprint_vel if keys[pygame.K_LSHIFT] else self.walk_vel
            moving_state = "sprinting" if keys[pygame.K_LSHIFT] else "walking"
            self._apply_directional_input(keys, velocity, moving_state)
        else:
            self.state = "standing"

        if self.state == "walking":
            self._drain_stamina_on_walk()
        elif self.state == "sprinting":
            self._drain_stamina_on_sprint()
        else:
            self._regenerate_stamina()

        self.update_hitbox()

    def _apply_directional_input(
        self,
        keys: pygame.key.ScancodeWrapper,
        velocity: int,
        moving_state: str,
    ) -> None:
        if keys[pygame.K_a]:
            self.move_x(-velocity)
            self.direction = "left"
            self.state = moving_state
        if keys[pygame.K_d]:
            self.move_x(velocity)
            self.direction = "right"
            self.state = moving_state
        if keys[pygame.K_w]:
            self.move_y(-velocity)
            self.direction = "up"
            self.state = moving_state
        if keys[pygame.K_s]:
            self.move_y(velocity)
            self.direction = "down"
            self.state = moving_state

    def update_hitbox(self) -> None:
        self.hitbox.topleft = self.get_hitbox_pos_from_rect()

    def _check_special_tile_collision(
        self,
        special_tile_rects: list[pygame.Rect],
        time_remaining: int,
    ) -> None:
        if time_remaining > 0:
            self.on_special_tile = any(
                self.hitbox.colliderect(tile_rect) for tile_rect in special_tile_rects
            )

    def _update_teleportation(self, sound: Sound) -> None:
        if self.t_particles.has_disapparated:
            self.init_teleportation()
            return

        if not self.is_teleporting:
            return

        multiplier = frame_multiplier(self.metrics.delta_time, 3)
        particles_d_idx = self.t_particles.disapparition_idx

        if particles_d_idx == 6 * multiplier and self.destination_position is not None:
            dest_x, dest_y = self.destination_position
            self.rect.topleft = (dest_x, dest_y)
            self.update_hitbox()
            self.destination_position = None

        if particles_d_idx >= 3 * multiplier and not self.t_sizedecrease.has_disapparated:
            self.start_sizedecrease = True

        if particles_d_idx >= 5 * multiplier and not self.disapparition_played:
            sound.play_disapparition()
            self.disapparition_played = True

        particles_a_idx = self.t_particles.apparition_idx
        if (
            particles_a_idx >= 0
            and self.t_sizedecrease.has_disapparated
            and not self.t_sizedecrease.has_apparated
        ):
            self.start_sizeincrease = True

        if (
            particles_a_idx >= 0
            and self.t_sizedecrease.has_disapparated
            and not self.apparition_played
        ):
            sound.play_apparition()
            self.apparition_played = True

    def move_x(self, vel: int) -> None:
        room = self.metrics.room_rect
        candidate = self.hitbox.copy()
        candidate.x += int(vel * self.metrics.delta_time)
        if not edge_collision(candidate, room):
            self.rect.x += vel * round(self.metrics.delta_time)
            self.update_hitbox()
            return

        # Clamp symmetrically to left or right room edges without getting stuck
        if candidate.left <= room.left:
            clamped_hitbox_x = room.left + 1
        elif candidate.right >= room.right:
            clamped_hitbox_x = room.right - self.hitbox.width - 1
        else:
            return
        self.rect.x = self.get_rect_pos_from_hitbox(clamped_hitbox_x, self.hitbox.y)[0]
        self.update_hitbox()

    def move_y(self, vel: int) -> None:
        room = self.metrics.room_rect
        candidate = self.hitbox.copy()
        candidate.y += int(vel * self.metrics.delta_time)
        if not edge_collision(candidate, room):
            self.rect.y += vel * round(self.metrics.delta_time)
            self.update_hitbox()
            return

        # Clamp symmetrically to top or bottom room edges without getting stuck
        if candidate.top <= room.top:
            clamped_hitbox_y = room.top + 1
        elif candidate.bottom >= room.bottom:
            clamped_hitbox_y = room.bottom - self.hitbox.height - 1
        else:
            return
        self.rect.y = self.get_rect_pos_from_hitbox(self.hitbox.x, clamped_hitbox_y)[1]
        self.update_hitbox()

    def get_hitbox_pos_from_rect(
        self,
        x: int | None = None,
        y: int | None = None,
    ) -> tuple[int, int]:
        offset_x, offset_y = self._data["recttohitbox_offset"]
        base_x = self.rect.x if x is None else x
        base_y = self.rect.y if y is None else y
        return (base_x + offset_x, base_y + offset_y)

    def get_rect_pos_from_hitbox(
        self,
        x: int | None = None,
        y: int | None = None,
    ) -> tuple[int, int]:
        offset_x, offset_y = self._data["recttohitbox_offset"]
        base_x = self.hitbox.x if x is None else x
        base_y = self.hitbox.y if y is None else y
        return (base_x - offset_x, base_y - offset_y)

    def _drain_stamina_on_walk(self) -> None:
        if (time.perf_counter() - self.last_walk) * 1000 >= self.walk_stamina_degenerate_ms:
            if self.stats["stamina"] > 0:
                self.stats["stamina"] -= 1
            self.last_walk = time.perf_counter()

    def _drain_stamina_on_sprint(self) -> None:
        if (time.perf_counter() - self.last_sprint) * 1000 >= self.sprint_stamina_degenerate_ms:
            if self.stats["stamina"] > 0:
                self.stats["stamina"] -= 1
            self.last_sprint = time.perf_counter()

    def _regenerate_stamina(self) -> None:
        now = time.perf_counter()
        walk_dt = (now - self.last_walk) * 1000
        sprint_dt = (now - self.last_sprint) * 1000
        if walk_dt >= self.stamina_regenerate_ms and sprint_dt >= self.stamina_regenerate_ms:
            if self.stats["stamina"] < self.maximum_stats["stamina"]:
                self.stats["stamina"] += 1
            self.last_walk = now
            self.last_sprint = now

    def teleport(self, event: pygame.event.Event) -> None:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        if self.stats["mana"] != self.maximum_stats["mana"]:
            return

        mouse_x, mouse_y = pygame.mouse.get_pos()
        virtual_x = int(mouse_x / self.metrics.enlarge)
        virtual_y = int(mouse_y / self.metrics.enlarge)
        if not self.metrics.room_rect.collidepoint(virtual_x, virtual_y):
            return

        from_position = (self.rect.x, self.rect.y)
        self.destination_position = self.get_rect_pos_from_hitbox(virtual_x, virtual_y)
        self.t_particles.init_positions(from_position, self.destination_position)
        self.t_sizedecrease.init_positions(from_position, self.destination_position)
        self.is_teleporting = True
        self.stats["mana"] = 0
