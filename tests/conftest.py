"""Shared pytest fixtures for headless Pygame testing."""

import os
from collections.abc import Iterator

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from activate_agility.core.assets import AssetStore
from activate_agility.core.paths import get_assets_dir


@pytest.fixture(scope="session", autouse=True)
def pygame_session() -> Iterator[None]:
    """Initialize a headless Pygame display once per test session."""
    pygame.init()
    pygame.display.set_mode((64, 64))
    yield
    pygame.quit()


@pytest.fixture(scope="session")
def asset_store() -> AssetStore:
    """Return an ``AssetStore`` pointing at the repository's ``assets/`` directory."""
    return AssetStore(get_assets_dir())
