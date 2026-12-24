"""Spoken countdown audio controller."""

from activate_agility.core.assets import AssetStore

COUNTDOWN_AUDIO_PATHS: dict[int, str] = {
    1: "audio/voice/countdown/1.mp3",
    2: "audio/voice/countdown/2.mp3",
    3: "audio/voice/countdown/3.mp3",
}


class CountdownAudio:
    """Plays 3-2-1 spoken countdown cues once per round."""

    def __init__(self, assets: AssetStore, *, enabled: bool = True) -> None:
        self._sounds = {
            number: assets.load_sound(path) for number, path in COUNTDOWN_AUDIO_PATHS.items()
        }
        self.enabled = enabled
        self.reset_played()

    def play(self, number: int) -> None:
        """Play the spoken cue for ``number`` (1, 2, or 3) if enabled."""
        if self.enabled and number in self._sounds:
            self._sounds[number].play()

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable countdown voice playback."""
        self.enabled = enabled

    def reset_played(self) -> None:
        """Mark all countdown cues as unplayed for a new round."""
        self.audio_played: dict[int, bool] = {1: False, 2: False, 3: False}
