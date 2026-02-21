"""
connect4.player
~~~~~~~~~~~~~~~
Abstract player interface and concrete implementations.

Players
-------
- :class:`HumanPlayer`  – reads column input from stdin.
- :class:`AIPlayer`     – picks the best move from :class:`ProbeDB`.
- :class:`RandomPlayer` – picks a random legal move (useful for testing).
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from connect4.board import Board
    from connect4.probe import ProbeDB, Outcome


class Player(ABC):
    """Abstract base for all player types."""

    def __init__(self, name: str, symbol: str) -> None:
        self.name = name
        self.symbol = symbol  # single character displayed on the board

    @abstractmethod
    def choose_move(self, board: "Board") -> int:
        """
        Return the column index the player wishes to play.

        Parameters
        ----------
        board:
            The current board state from this player's perspective.

        Returns
        -------
        int
            A legal column index in ``[0, board.width)``.
        """

    def __repr__(self) -> str:
        return f"{type(self).__name__}(name={self.name!r})"


# ------------------------------------------------------------------ #
# Concrete players                                                    #
# ------------------------------------------------------------------ #


class HumanPlayer(Player):
    """Reads a column number from stdin with validation and re-prompting."""

    def __init__(self, name: str = "Human", symbol: str = "●") -> None:
        super().__init__(name, symbol)

    def choose_move(self, board: "Board") -> int:
        legal = board.legal_moves()
        while True:
            raw = input(f"  {self.name} – enter column (0-{board.width - 1}): ").strip()
            if raw.lstrip("-").isdigit():
                col = int(raw)
                if col in legal:
                    return col
                print(f"  ✗  Column {col} is not available. Legal moves: {legal}")
            else:
                print("  ✗  Please enter a number.")


class AIPlayer(Player):
    """
    Optimal AI backed by the WDL probe database.

    If multiple moves share the best outcome the agent picks one at random
    among them (avoids telegraphing forced-win lines unnecessarily).
    """

    def __init__(
        self,
        db: "ProbeDB",
        name: str = "AI",
        symbol: str = "●",
    ) -> None:
        super().__init__(name, symbol)
        self._db = db

    def choose_move(self, board: "Board") -> int:
        ranked = self._db.move_ranking(board)
        if not ranked:
            raise RuntimeError("No legal moves available – game should have ended.")

        # Filter to the tier of the best available outcome
        best_outcome = ranked[0][1]
        best_cols = [col for col, outcome in ranked if outcome == best_outcome]
        chosen = random.choice(best_cols)

        # Print analysis for transparency
        self._print_analysis(ranked, chosen)
        return chosen

    def _print_analysis(
        self,
        ranked: list[tuple[int, "Outcome"]],
        chosen: int,
    ) -> None:
        labels = " ".join(
            f"\033[1m{col}:{outcome.name[0]}\033[0m" if col == chosen else f"{col}:{outcome.name[0]}"
            for col, outcome in sorted(ranked)
        )
        print(f"  {self.name} analysis → {labels}  (playing {chosen})")


class RandomPlayer(Player):
    """Plays a uniformly random legal move. Useful for benchmarking."""

    def __init__(
        self,
        name: str = "Random",
        symbol: str = "●",
        seed: int | None = None,
    ) -> None:
        super().__init__(name, symbol)
        self._rng = random.Random(seed)

    def choose_move(self, board: "Board") -> int:
        legal = board.legal_moves()
        return self._rng.choice(legal)
