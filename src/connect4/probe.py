"""
connect4.probe
~~~~~~~~~~~~~~
The underlying C/Cython solver returns:
  -  1  →  current side-to-move **wins** with perfect play
  -  0  →  perfect play results in a **draw**
  - -1  →  current side-to-move **loses** with perfect play
  - 127 →  position not found in the database (out-of-scope ply/position)
"""

from __future__ import annotations

import sys
from enum import IntEnum
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from connect4.board import Board

class Outcome(IntEnum):
    """Perfect-play outcome for the side to move."""
    LOSS = -1
    DRAW = 0
    WIN = 1
    UNKNOWN = 127  # position not in database

    def invert(self) -> Outcome:
        """Return the outcome from the opponent's perspective."""
        if self == Outcome.WIN:
            return Outcome.LOSS
        if self == Outcome.LOSS:
            return Outcome.WIN
        return self

    def __str__(self) -> str:
        return self.name.capitalize()


class SolverError(RuntimeError):
    """Raised when the underlying C solver cannot be initialised."""


class ProbeDB:
    """
    Manages the lifecycle of the probe database.

    Example
    -------
    >>> with ProbeDB(folder="/path/to/solution") as db:
    ...     outcome = db.query(board)
    """

    def __init__(
        self,
        width: int = 7,
        height: int = 6,
        folder: str | Path = ".",
        *,
        no_mmap: bool = False,
    ) -> None:
        self._width = width
        self._height = height
        self._folder = Path(folder)
        self._no_mmap = no_mmap
        self._probe: object | None = None  # lazy-init

    def __enter__(self) -> "ProbeDB":
        self._open()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        """Explicitly release C resources (called automatically by context manager)."""
        self._probe = None

    def _open(self) -> None:
        """Initialise the C probe (idempotent)."""
        if self._probe is not None:
            return
        try:
            import connect4_python
        except ModuleNotFoundError as exc:
            raise SolverError(
                "The 'connect4_python' extension is not installed. "
                "Build it with: python3 ./src/setup_connect4.py build_ext --inplace"
            ) from exc

        self._probe = connect4_python.Connect4Probe(
            width=self._width,
            height=self._height,
            folder=str(self._folder),
            no_mmap=self._no_mmap,
        )

    @property
    def is_open(self) -> bool:
        return self._probe is not None

    def query(self, board: Board) -> Outcome:
        """
        Return the :class:`Outcome` for the position.

        Parameters
        ----------
        board:
            The position to probe.

        Returns
        -------
        Outcome
            One of WIN / DRAW / LOSS / UNKNOWN.
        """
        if self._probe is None:
            self._open()
        raw: int = self._probe.probe(board.player, board.mask)
        return Outcome(raw if raw in Outcome._value2member_map_ else 127)

    def move_ranking(self, board: Board) -> list[tuple[int, Outcome]]:
        """
        Evaluate every legal move and return a ranked list.

        Returns
        -------
        list of (col, outcome_for_current_player) sorted best-first.
        The outcome is expressed from the *current* player's perspective.
        """
        results: list[tuple[int, Outcome]] = []
        for col in board.legal_moves():
            next_board = board.play(col)
            outcome = self.query(next_board)
            results.append((col, outcome.invert()))

        _rank = {Outcome.WIN: 0, Outcome.DRAW: 1, Outcome.LOSS: 2, Outcome.UNKNOWN: 3}
        results.sort(key=lambda t: _rank[t[1]])
        return results
