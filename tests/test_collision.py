"""Tests for room boundary collision detection."""

import pygame

from activate_agility.utils.collision import edge_collision


def test_rect_strictly_inside_has_no_collision() -> None:
    room = pygame.Rect(32, 60, 576, 272)
    player = pygame.Rect(100, 100, 12, 7)
    assert edge_collision(player, room) is False


def test_rect_touching_each_edge_collides() -> None:
    room = pygame.Rect(32, 60, 576, 272)
    assert edge_collision(pygame.Rect(32, 100, 12, 7), room) is True  # left
    assert edge_collision(pygame.Rect(596, 100, 12, 7), room) is True  # right
    assert edge_collision(pygame.Rect(100, 60, 12, 7), room) is True  # top
    assert edge_collision(pygame.Rect(100, 325, 12, 7), room) is True  # bottom


def test_rect_outside_room_collides() -> None:
    room = pygame.Rect(32, 60, 576, 272)
    assert edge_collision(pygame.Rect(10, 100, 12, 7), room) is True
    assert edge_collision(pygame.Rect(620, 100, 12, 7), room) is True
    assert edge_collision(pygame.Rect(100, 10, 12, 7), room) is True
    assert edge_collision(pygame.Rect(100, 400, 12, 7), room) is True
