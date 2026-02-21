#!/usr/bin/env python3
"""
connect4_main.py
~~~~~~~~~~~~~~~~
Command-line entry point for the Connect4 game.

Usage examples
--------------
# Human vs AI (default)
python connect4_main.py

# Human vs Human
python connect4_main.py --mode human-human

# AI vs AI (watch the solver play itself)
python connect4_main.py --mode ai-ai

# Custom board size
python connect4_main.py --width 6 --height 5

# Custom solution folder
python connect4_main.py --solution /path/to/solution
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from the src/ directory without installing the package.
sys.path.insert(0, str(Path(__file__).parent))

from connect4 import (
    AIPlayer,
    Game,
    HumanPlayer,
    Player,
    ProbeDB,
    RandomPlayer,
    SolverError,
)


# ────────────────────────────────────────────────────────────────────────────
# CLI Argument Parsing
# ────────────────────────────────────────────────────────────────────────────

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="connect4",
        description="Connect4 with perfect-play AI backed by a WDL probe database.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--mode",
        choices=["human-ai", "ai-human", "human-human", "ai-ai", "human-random", "random-ai"],
        default="human-ai",
        help="Game mode: who plays RED vs YELLOW (first = RED / Player 1).",
    )
    parser.add_argument(
        "--solution",
        type=Path,
        default=Path(__file__).parent.parent / "assets" / "solution",
        help="Path to the WDL solution folder.",
    )
    parser.add_argument("--width",  type=int, default=7, help="Board width (columns).")
    parser.add_argument("--height", type=int, default=6, help="Board height (rows).")
    parser.add_argument(
        "--no-mmap",
        action="store_true",
        help="Load the database into RAM instead of using mmap.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress board printing (only show results).",
    )
    parser.add_argument(
        "--games",
        type=int,
        default=1,
        help="Number of games to play sequentially (useful for AI vs AI benchmarks).",
    )
    return parser


# ────────────────────────────────────────────────────────────────────────────
# Player factory
# ────────────────────────────────────────────────────────────────────────────

_CODE = {"human": "h", "ai": "a", "random": "r"}


def _make_players(
    mode: str,
    db: ProbeDB | None,
    names: tuple[str, str] = ("Player 1", "Player 2"),
) -> tuple[Player, Player]:
    """
    Construct a (player1, player2) pair from the mode string.

    Parameters
    ----------
    mode:
        Hyphenated string like ``'human-ai'``, ``'ai-ai'``, etc.
    db:
        An open :class:`ProbeDB` instance (required when mode contains 'ai').
    names:
        Display names for the two players.
    """
    def _make(word: str, name: str, symbol: str) -> Player:
        if word == "human":
            return HumanPlayer(name=name, symbol=symbol)
        if word == "ai":
            assert db is not None, "DB must be provided for AI players."
            return AIPlayer(db=db, name=name, symbol=symbol)
        if word == "random":
            return RandomPlayer(name=name, symbol=symbol)
        raise ValueError(f"Unknown player type: {word!r}")

    p1_word, p2_word = mode.split("-")
    p1 = _make(p1_word, names[0], "●")
    p2 = _make(p2_word, names[1], "●")
    return p1, p2


# ────────────────────────────────────────────────────────────────────────────
# Main
# ────────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    needs_db = "ai" in args.mode.split("-")
    db: ProbeDB | None = None

    try:
        if needs_db:
            if not args.solution.is_dir():
                print(
                    f"\n  ✗  Solution folder not found: {args.solution}\n"
                    "     Pass --solution <path> to specify the correct location.\n",
                    file=sys.stderr,
                )
                return 1
            db = ProbeDB(
                width=args.width,
                height=args.height,
                folder=args.solution,
                no_mmap=args.no_mmap,
            )
            # Open eagerly so we fail fast before printing the board.
            db._open()

        _default_names: dict[str, tuple[str, str]] = {
            "human-ai":     ("Human",    "AI"),
            "ai-human":     ("AI",       "Human"),
            "human-human":  ("Player 1", "Player 2"),
            "ai-ai":        ("AI Red",   "AI Yellow"),
            "human-random": ("Human",    "Random"),
            "random-ai":    ("Random",   "AI"),
        }
        player_names = _default_names.get(args.mode, ("Player 1", "Player 2"))

        players = _make_players(args.mode, db, player_names)
        game = Game(
            players=players,
            width=args.width,
            height=args.height,
            verbose=not args.quiet,
        )

        wins: dict[str, int] = {p.name: 0 for p in players}
        draws = 0

        for game_num in range(1, args.games + 1):
            if args.games > 1:
                print(f"\n{'═' * 36}")
                print(f"  Game {game_num} / {args.games}")

            result = game.play()
            summary = result.summary(players)

            if result.is_draw:
                draws += 1
                print(f"\n  ══  {summary}  ══\n")
            else:
                assert result.winner is not None
                wins[result.winner.name] += 1
                print(f"\n  🏆  {summary}  🏆\n")

        if args.games > 1:
            print(f"\n{'─' * 36}")
            print(f"  Results over {args.games} games:")
            for name, count in wins.items():
                print(f"    {name}: {count} win(s)")
            print(f"    Draws: {draws}")
            print()

    except SolverError as exc:
        print(f"\n  ✗  Solver error: {exc}\n", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n\n  Game interrupted. Goodbye!\n")
        return 0
    finally:
        if db is not None:
            db.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
