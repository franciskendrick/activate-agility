"""Collision detection helpers."""

import pygame


def edge_collision(rect: pygame.Rect, room_rect: pygame.Rect) -> bool:
    """Return ``True`` if ``rect`` touches or extends outside ``room_rect``."""
    inside = (
        room_rect.left < rect.left
        and room_rect.right > rect.right
        and room_rect.top < rect.top
        and room_rect.bottom > rect.bottom
    )
    return not inside
