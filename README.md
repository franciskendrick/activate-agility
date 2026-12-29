# Activate: Agility

A single-player arcade agility game built with Python and [pygame-ce](https://pyga.me/), inspired by [Activate Games](https://www.tiktok.com/@activatecanada) (specifically [this video](https://www.tiktok.com/@activatecanada/video/7036971697014148357?is_copy_url=1&is_from_webapp=v1)).

## Features

- **Color-Tile Agility Gameplay**: Spot the target color indicator and sprint to a matching tile inside the `36×17` grid before the 3-second countdown hits zero.
- **Health, Mana & Teleport Ability**: Manage health, stamina (sprinting drains stamina), and mana earned from winning rounds—once mana is full, left-click anywhere in the room to teleport directly to your cursor.
- **Resizable 16:9 Window & Borderless Fullscreen**: Drag-resizable (`640×360` minimum) window with live 16:9 snapping on Windows, background-matched margins on non-16:9 maximized/fullscreen displays, and borderless fullscreen via Options or `F11`.
- **Anti-Cheat Auto-Pause**: Automatically pauses, grays out tiles immediately, and preserves remaining round time if the window is minimized, loses focus, or has its title bar/border clicked on Windows.

## Project Structure

```text
activate-agility/
├── assets/                     # Pixel-art sprites, UI sheets, music, SFX, and CREDITS.md
├── src/
│   └── activate_agility/
│       ├── __main__.py         # `python -m activate_agility` entry point
│       ├── app.py              # `main()` launcher
│       ├── audio/              # Music, SFX, countdown, and color-identifier audio
│       ├── core/               # Config, engine loop, paths, save data, scenes, Win32 hook
│       ├── entities/           # Player movement, stamina, teleport particles & scaling
│       ├── scenes/             # Menu, Game, Paused, Options, and GameOver scenes
│       ├── ui/                 # Bitmap font, buttons, cursors, animations, palettes, panels
│       └── utils/              # Collision, color palette swap, and sprite slicing helpers
├── tests/                      # Headless pytest suite (core, scenes, window, Win32 hook, assets)
├── LICENSE
└── pyproject.toml
```

## Controls

- **WASD**: Move
- **Left Shift**: Sprint (drains stamina faster)
- **Left Click**: Teleport to cursor (when mana is full and cursor is inside the room)
- **F11**: Toggle borderless fullscreen
- **Esc**: Pause / resume
- **Alt+F4**: Quit

## Setup & Running

Requires **Python 3.12+** (`pygame-ce` and `platformdirs` are installed automatically).

```bash
pip install -e .
activate-agility
# or:
python -m activate_agility
```

For development (testing & linting):

```bash
pip install -e ".[dev]"
```

## Running Tests

```bash
python -m pytest -v
ruff check src tests
ruff format --check src tests
```

## Save Data

High scores, options, and the last windowed size are stored in your OS user data directory via `platformdirs` (`gamestatus.json`) rather than inside the repository:

- **Windows**: `%LOCALAPPDATA%\activate-agility\gamestatus.json`
- **macOS**: `~/Library/Application Support/activate-agility/gamestatus.json`
- **Linux**: `~/.local/share/activate-agility/gamestatus.json`

## Recommendations

Based on the development experience of building **Activate: Agility**, the following improvements are recommended for future iterations:

### 1. Additional Game Modes (Activate Games Inspiration)
* **Issue:** The game currently offers only one continuous round-based mode, which limits replayability compared to the variety of rooms in Activate Games.
* **Recommendation:** Add selectable game modes—such as safe-zone survival, shrinking/shifting hazards, timed score rush, or multi-color sequence challenges—so the experience aligns more closely with the Activate Games inspiration.

### 2. Interactive Tutorial Scene
* **Issue:** New players jump directly into the 3-second countdown with no in-game explanation of the color indicator, stamina drain, or mana-powered teleport.
* **Recommendation:** Add a dedicated `TutorialScene` walking players through movement, sprinting, spotting the target color tile, and teleporting before starting a scored run.

### 3. Low-Timer Countdown & Tension Feedback
* **Issue:** When the round timer counts down toward zero, there are no pulsing visual cues or escalating tension effects to convey urgency.
* **Recommendation:** Add a pulsing vignette/border warning and escalating audio cues as the countdown nears zero so players feel the pressure of each closing round.

### 4. Colorblind-Friendly Tile Symbols & Patterns
* **Issue:** Core gameplay relies on distinguishing 6 solid tile colors quickly, making the game difficult or inaccessible for players with color vision deficiency.
* **Recommendation:** Add an optional colorblind mode that overlays distinct geometric symbols or patterns on both the floor tiles and the target color indicator badge.

### 5. Audio Volume Sliders & Display Presets
* **Issue:** Players can toggle music and sound effects on or off and drag-resize the window, but cannot fine-tune volume levels or pick quick resolution presets in Options.
* **Recommendation:** Add separate music and SFX volume sliders in `OptionsScene`.

### 6. 60 FPS & Seconds-Based Delta Time
* **Issue:** The game loop is currently capped at `30 FPS` with delta time normalized to a 30 FPS baseline, which can make movement and animations feel less fluid than 60 FPS.
* **Recommendation:** Upgrade `TARGET_FPS` to `60` and convert movement and animation timers to pure seconds-based delta time (`dt`) for smoother, frame-rate-independent gameplay.

### 7. Cross-Platform Resize Snapping & Auto-Pause
* **Issue:** Live 16:9 `WM_SIZING` snapping and immediate title-bar click auto-pause currently rely on the Windows-only `Win32WindowHook`.
* **Recommendation:** Explore platform-appropriate resize constraints and focus/window-state hooks on macOS and Linux so resize snapping and anti-cheat auto-pause behave consistently across operating systems.

## Credits

See [assets/CREDITS.md](assets/CREDITS.md) for original audio and asset attributions.

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE).
