# Activate: Agility

**Activate: Agility** is a single-player game inspired by [Activate Games](https://www.tiktok.com/@activatecanada) (specifically [this video](https://www.tiktok.com/@activatecanada/video/7036971697014148357?is_copy_url=1&is_from_webapp=v1)), built with Python and [pygame-ce](https://pyga.me/).

## Requirements

- Python 3.12+
- `pygame-ce`
- `platformdirs`

## Installation

```bash
pip install -e .
```

For development (testing & linting):

```bash
pip install -e ".[dev]"
```

## Running the Game

```bash
activate-agility
```

or:

```bash
python -m activate_agility
```

## Controls

- **WASD**: Move
- **Left Shift**: Sprint (drains stamina faster)
- **Left Click**: Teleport to cursor (when mana is full and cursor is inside the room)
- **Esc**: Pause / resume
- **Alt+F4**: Quit

## Save Data

High scores and options are stored in your OS user data directory via `platformdirs` (`gamestatus.json`) rather than inside the repository:

- **Windows**: `%LOCALAPPDATA%\activate-agility\gamestatus.json`
- **macOS**: `~/Library/Application Support/activate-agility/gamestatus.json`
- **Linux**: `~/.local/share/activate-agility/gamestatus.json`

## Development

```bash
ruff check src tests
ruff format --check src tests
pytest -v
```

## Known Notes

- The **Fullscreen** toggle in the Options window is persisted in settings but currently has no effect on display mode (the window always opens sized to your monitor resolution).

## Credits

See [assets/CREDITS.md](assets/CREDITS.md) for original audio and asset attributions.

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE).
