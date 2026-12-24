"""Sound effects controller."""

from activate_agility.core.assets import AssetStore

SFX_PATHS: dict[str, str] = {
    "button_click": "audio/sfx/button_click.mp3",
    "pause": "audio/sfx/pause.mp3",
    "game_over": "audio/sfx/game_over.mp3",
    "lost_life": "audio/sfx/lost_life.mp3",
    "win": "audio/sfx/win.mp3",
    "ability_ready": "audio/sfx/ability_ready.mp3",
    "disapparition": "audio/sfx/disapparition.mp3",
    "apparition": "audio/sfx/apparition.mp3",
}


class Sound:
    """Loads and plays game sound effects gated by the sound toggle."""

    def __init__(self, assets: AssetStore, *, enabled: bool = True) -> None:
        self._sounds = {name: assets.load_sound(path) for name, path in SFX_PATHS.items()}
        self.enabled = enabled

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable sound effect playback."""
        self.enabled = enabled

    def play(self, name: str) -> None:
        """Play a named sound effect if enabled."""
        if self.enabled:
            self._sounds[name].play()

    def play_button_click(self) -> None:
        self.play("button_click")

    def play_pause(self) -> None:
        self.play("pause")

    def play_gameover(self) -> None:
        self.play("game_over")

    def play_lost(self) -> None:
        self.play("lost_life")

    def play_win(self) -> None:
        self.play("win")

    def play_abilityready(self) -> None:
        self.play("ability_ready")

    def play_disapparition(self) -> None:
        self.play("disapparition")

    def play_apparition(self) -> None:
        self.play("apparition")
