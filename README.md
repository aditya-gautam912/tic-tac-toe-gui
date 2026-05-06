# Professional Tic-Tac-Toe Game with Tkinter

A recruiter-ready Python desktop game that demonstrates object-oriented design, constant-time winner detection, responsive Tkinter UI engineering, replayable match history, persistent settings, and executable packaging support.

## Project Structure

- `main.py` - application entry point
- `gui.py` - Tkinter interface, settings dialog, save-state UX, replay controls
- `game_logic.py` - OOP game engine, stats, settings model, round history model
- `ai_engine.py` - minimax AI with difficulty levels
- `tests/` - unit tests for game logic and AI behavior
- `assets/` - icon assets for the app and packaged build
- `tic_tac_toe.spec` - PyInstaller spec for Windows executable generation
- `installer.iss` - Inno Setup script for installer creation
- `build.ps1` - repeatable PowerShell build script

## Features

- `Player X` vs `Player O`
- `Human vs AI` with `Easy`, `Medium`, and `Hard`
- Optimized `O(1)` winner detection using row, column, and diagonal counters
- Responsive canvas-based board rendering
- Hover feedback and animated win-line highlight
- Undo move support
- Restart round and reset scoreboard controls
- Turn timer with automatic fallback move
- Dark and light themes
- Settings dialog with persisted preferences
- Autosave plus named save states
- Match history and replay controls
- Score tracking and draw statistics

## Optimization Logic

The engine avoids rescanning the full board after every move. Instead it maintains:

- `row_counts[3]`
- `col_counts[3]`
- `diag_count`
- `anti_diag_count`

`X` contributes `+1` and `O` contributes `-1`. After a move, only the affected row, column, and relevant diagonals are updated. If any absolute counter reaches `3`, the move created a win. This keeps winner evaluation constant-time and ensures the UI stays responsive even as animation, replay, and save-state features are layered on top.

## AI Decision-Making

The AI uses minimax scoring on the 3x3 board:

- `Easy` chooses a random legal move
- `Medium` mixes random play with minimax
- `Hard` uses full minimax and is effectively unbeatable

Scoring strategy:

- positive score for AI wins
- negative score for human wins
- zero for forced draws
- depth-aware scoring so faster wins and slower losses are preferred

## Setup

1. Ensure Python `3.10+` is installed.
2. Open a terminal in the project folder.
3. Run:

```bash
python main.py
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Packaging as an Executable

Install packaging dependency:

```bash
python -m pip install -r requirements.txt
```

Build the executable with PyInstaller:

```powershell
.\build.ps1
```

Artifacts:

- `dist\ProfessionalTicTacToe\ProfessionalTicTacToe.exe`
- `assets\app_icon.ico` used by the executable and installer

To create a Windows installer:

1. Install Inno Setup.
2. Build the executable first.
3. Open `installer.iss` in Inno Setup Compiler.
4. Compile the installer script.

## Save-State UX

- `Quick Save` writes to `data\saves\autosave.json`
- `Save As` creates named snapshots under `data\saves\`
- settings are stored in `data\settings.json`
- autosave can be enabled or disabled from the settings dialog
- the app automatically restores the autosave on launch when enabled

## Match Replay

Every completed round is captured as a `RoundRecord` containing:

- winner or draw result
- play mode and AI difficulty
- timestamp
- ordered move history

Replay controls can:

- auto-play a completed round
- step backward
- step forward
- exit replay and return to the live board

## GitHub Workflow

Recommended branch model:

- `main` for stable releases
- `develop` for integration
- feature branches such as `feature/replay-system` or `feature/desktop-packaging`

Recommended commit naming:

- `feat: add persistent settings dialog`
- `feat: implement match history replay system`
- `test: add unit coverage for game logic and AI`
- `build: add pyinstaller and installer scripts`
- `docs: update readme with packaging workflow`

Suggested workflow:

1. Create a feature branch from `develop`.
2. Keep commits focused on one change set.
3. Open a pull request into `develop`.
4. Run tests before review and before merge.
5. Tag releases from `main` after packaging validation.

## Future Enhancements

- export replay history to JSON or GIF
- local profile system with leaderboards
- cloud sync for saves and statistics
- sockets or WebSockets for online multiplayer
- accessibility settings for colorblind-friendly themes
- richer audio with cross-platform fallback support
- CI pipeline for test and packaging checks
