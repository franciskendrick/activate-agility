"""Application entry point."""

from activate_agility.core.engine import GameEngine


def main() -> None:
    """Create and run the game engine."""
    engine = GameEngine()
    engine.run()
