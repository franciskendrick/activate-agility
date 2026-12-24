"""Spoken target-color audio cues."""

from activate_agility.core.assets import AssetStore

COLOR_AUDIO_PATHS: dict[int, str] = {
    0: "audio/voice/colors/red.mp3",
    1: "audio/voice/colors/yellow.mp3",
    2: "audio/voice/colors/green.mp3",
    3: "audio/voice/colors/blue.mp3",
    4: "audio/voice/colors/purple.mp3",
    5: "audio/voice/colors/white.mp3",
}


class SpecialColorAudioIdentifier:
    """Plays the spoken name of the target special tile color."""

    def __init__(self, assets: AssetStore, *, enabled: bool = True) -> None:
        self._sounds = {idx: assets.load_sound(path) for idx, path in COLOR_AUDIO_PATHS.items()}
        self.enabled = enabled

    def play(self, color_index: int) -> None:
        """Play the spoken cue for ``color_index`` (0..5) if enabled."""
        if self.enabled and color_index in self._sounds:
            self._sounds[color_index].play()

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable spoken color cue playback."""
        self.enabled = enabled
