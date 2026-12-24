"""Background music controller."""

import pygame

from activate_agility.core.assets import AssetStore

THEME_MUSIC_PATH = "audio/music/theme.mp3"


class Music:
    """Manages looping background music playback and mute state."""

    def __init__(self, assets: AssetStore, *, enabled: bool = True, volume: float = 0.5) -> None:
        pygame.mixer.music.load(str(assets.resolve(THEME_MUSIC_PATH)))
        pygame.mixer.music.set_volume(volume)

        if enabled:
            pygame.mixer.music.play(-1)
            self.played = True
        else:
            self.played = False

    def set_enabled(self, enabled: bool) -> None:
        """Start, resume, or pause music depending on ``enabled``."""
        if enabled:
            if self.played:
                pygame.mixer.music.unpause()
            else:
                pygame.mixer.music.play(-1)
                self.played = True
        else:
            pygame.mixer.music.pause()
