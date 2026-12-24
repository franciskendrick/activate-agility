"""Centralized, lazy-loading asset store with caching."""

import json
from pathlib import Path
from typing import Any

import pygame


class AssetStore:
    """Loads and caches images, JSON configs, and sounds relative to ``assets_dir``."""

    def __init__(self, assets_dir: Path) -> None:
        self.assets_dir = assets_dir
        self._images: dict[tuple[str, bool], pygame.Surface] = {}
        self._json: dict[str, Any] = {}
        self._sounds: dict[str, pygame.mixer.Sound] = {}

    def resolve(self, rel_path: str) -> Path:
        """Resolve a relative POSIX-style asset path to an absolute Path."""
        return self.assets_dir / rel_path

    def load_image(self, rel_path: str, *, convert: bool = False) -> pygame.Surface:
        """Load and cache an image surface."""
        key = (rel_path, convert)
        if key not in self._images:
            surface = pygame.image.load(str(self.resolve(rel_path)))
            if convert:
                surface = surface.convert()
            self._images[key] = surface
        return self._images[key]

    def load_json(self, rel_path: str) -> Any:
        """Load and cache a JSON file."""
        if rel_path not in self._json:
            with self.resolve(rel_path).open(encoding="utf-8") as handle:
                self._json[rel_path] = json.load(handle)
        return self._json[rel_path]

    def load_sound(self, rel_path: str) -> pygame.mixer.Sound:
        """Load and cache a sound effect."""
        if rel_path not in self._sounds:
            self._sounds[rel_path] = pygame.mixer.Sound(str(self.resolve(rel_path)))
        return self._sounds[rel_path]

    def list_sorted_dirs(self, rel_path: str) -> list[str]:
        """Return sorted names of immediate subdirectories under ``rel_path``."""
        target = self.resolve(rel_path)
        return sorted(entry.name for entry in target.iterdir() if entry.is_dir())

    def list_sorted_files(self, rel_path: str) -> list[str]:
        """Return sorted names of immediate files under ``rel_path``."""
        target = self.resolve(rel_path)
        return sorted(entry.name for entry in target.iterdir() if entry.is_file())
