# Connect4 — Perfect-Play AI

Connect4 with a perfect-play AI backed by a **WDL (Win/Draw/Loss) probe database**.  
The AI uses a pre-computed strong solution to play optimally from any position within the database's depth.

---

## Requirements

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (package manager)
- GCC or Clang (to compile the Cython extension)
- The third-party submodule: `Connect4-Strong-Solver`
- WDL solution files (`.bin`) placed in `assets/solution/`

---

## Setup

### 1. Clone with submodules

```bash
git clone --recurse-submodules <repo-url>
cd connect4
```

If you cloned without `--recurse-submodules`:

```bash
git submodule update --init --recursive
```

### 2. Create the virtual environment

```bash
uv sync --dev
```

### 3. Build the Cython extension

The extension must be built from the `src/` directory so the compiled `.so` lands in the right place:

```bash
cd src
uv run python setup_connect4.py build_ext --inplace
cd ..
```

This produces `src/connect4_python.cpython-*.so`.

### 4. Place the WDL solution files

Copy your `.bin` solution files into:

```
assets/solution/
```

The path can be overridden at runtime via the `STRONG_SOLUTION_DIR` environment variable.

---

## Running

```bash
# Human vs AI (default)
uv run python src/connect4_main.py

# Other modes
uv run python src/connect4_main.py --mode human-human
uv run python src/connect4_main.py --mode ai-ai
uv run python src/connect4_main.py --mode ai-human
uv run python src/connect4_main.py --mode human-random
uv run python src/connect4_main.py --mode random-ai
```

Human plays RED (first), AI plays YELLOW. Enter column numbers `0–6` when prompted.

---

## Testing

```bash
# All tests
uv run pytest

# Unit tests only (no solution files needed)
uv run pytest -m unit

# Integration tests (require solution files in assets/solution/)
uv run pytest -m integration
```

---

## Project Structure

```
src/
├── connect4/
│   ├── board.py       # Immutable bitboard state (Board, Cell)
│   ├── probe.py       # WDL probe database wrapper (ProbeDB, Outcome)
│   ├── player.py      # Player implementations (Human, AI, Random)
│   └── game.py        # Game loop and result (Game, GameResult)
├── extensions/
│   ├── connect4_python.pyx   # Cython interface
│   ├── connect4_bridge.c     # C bridge to the strong solver
│   └── connect4_bridge.h
├── setup_connect4.py  # Build script for the Cython extension
└── connect4_main.py   # Entry point

tests/
├── test_board.py      # Board and Cell unit tests
├── test_probe.py      # ProbeDB unit + integration tests
├── test_player.py     # Player unit tests
└── test_game.py       # Game and GameResult unit tests

assets/
└── solution/          # WDL .bin files (gitignored, not included)
```

---

## Rebuilding after `git clean`

If you accidentally remove generated files:

```bash
uv sync --dev                                              # restore .venv
cd src && uv run python setup_connect4.py build_ext --inplace && cd ..  # rebuild .so
```

The WDL solution files in `assets/` must be restored manually from a backup — they are not committed to the repository.
