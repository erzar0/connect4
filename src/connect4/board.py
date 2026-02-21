"""
connect4.board
~~~~~~~~~~~~~~
Compact bitboard representation of a Connect4 position.

The board is encoded with two 64-bit integers:
  - ``player`` – bits set for pieces belonging to the side to move.
  - ``mask``   – bits set for every occupied cell (both sides).

Opponent pieces are recovered as ``mask ^ player``.

Bit layout (7 × 6 default):
    .  .  .  .  .  .  .
    5 12 19 26 33 40 47
    4 11 18 25 32 39 46
    3 10 17 24 31 38 45
    2  9 16 23 30 37 44
    1  8 15 22 29 36 43
    0  7 14 21 28 35 42

Each column occupies (HEIGHT + 1) bits; the top-most bit of each
column is a sentinel / guard bit that is never set during legal play.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import ClassVar, Callable, Iterator

import connect4_python

class Colors:
    def str_wrapper(fun: Callable[[str], str]) -> Callable[[object], str]:
        def wrapper(text: object) -> str:
            return fun(str(text))
        return wrapper

    @staticmethod
    @str_wrapper
    def red(obj: object) -> str:
        return f"\033[91m{obj}\033[0m"

    @staticmethod
    @str_wrapper
    def yellow(obj: object) -> str:
        return f"\033[93m{obj}\033[0m"
        


class Cell(IntEnum):
    """Logical cell content from the perspective of an absolute (not STM) view."""
    EMPTY = 0
    RED = 1    # First player
    YELLOW = 2  # Second player


@dataclass(frozen=True, slots=True)
class Board:
    """
    Immutable bitboard state for a Connect4 position.

    Attributes:
        width:  Number of columns.
        height: Number of rows.
        player: Bitmask of pieces for the side-to-move.
        mask:   Bitmask of all occupied cells.
    """

    width: int = 7
    height: int = 6
    player: int = 0
    mask: int = 0

    _probe: ClassVar[object] = connect4_python.Connect4Probe()

    @property
    def bottom_mask(self) -> int:
        """Mask with the bottom cell of each column set."""
        result = 0
        for col in range(self.width):
            result |= 1 << col * (self.height + 1)
        return result

    @property
    def board_mask(self) -> int:
        """Mask covering all valid cells of the board."""
        return self.bottom_mask * ((1 << self.height) - 1)

    @property
    def ply(self) -> int:
        """Number of pieces currently on the board (0-indexed)."""
        return bin(self.mask).count("1")

    @property
    def side_to_move(self) -> int:
        """0 = first player (RED), 1 = second player (YELLOW)."""
        return self.ply % 2

    @property
    def opponent(self) -> int:
        """Bitmask of opponent pieces."""
        return self.mask ^ self.player

    def column_mask(self, col: int) -> int:
        """Return a mask covering all cells in *col* via the C extension."""
        return self._probe.get_column_mask(col)

    def is_legal(self, col: int) -> bool:
        """Return True if *col* is a valid, non-full column via the C extension."""
        if col < 0 or col >= self.width:
            return False
        return self._probe.is_legal(self.player, self.mask, col)

    def legal_moves(self) -> list[int]:
        """Return sorted list of legal column indices."""
        return [c for c in range(self.width) if self.is_legal(c)]

    def is_terminal(self) -> bool:
        """Return True if the board is a terminal state (win or draw)."""
        return self._alignment(self.opponent) or self.mask == self.board_mask

    def is_draw(self) -> bool:
        """Return True if the board is a drawn terminal state."""
        return self.mask == self.board_mask and not self._alignment(self.opponent)

    def winner_exists(self) -> bool:
        """Return True if the previous player (opponent) has won."""
        return self._alignment(self.opponent)

    def play(self, col: int) -> Board:
        """
        Apply move in *col* and return the resulting board.

        The side-to-move changes automatically: ``player`` in the
        returned board represents the new side to move.

        Raises:
            ValueError: If the column is illegal.
        """
        if not self.is_legal(col):
            raise ValueError(f"Column {col} is not a legal move.")

        move = (self.mask + self.bottom_mask) & self.column_mask(col)
        new_mask = self.mask | move
        new_player = self.mask ^ self.player  # = self.opponent (old opponent's pieces)
        return Board(
            width=self.width,
            height=self.height,
            player=new_player,
            mask=new_mask,
        )


    def cell_at(self, col: int, row: int) -> Cell:
        """Return the occupancy of a cell in absolute (non-STM) terms.

        Uses ``self.player`` to determine colour
        directly, which is O(1) and correct regardless of move order.
        """
        bit = row + (self.height + 1) * col
        if not ((self.mask >> bit) & 1):
            return Cell.EMPTY
             
        piece_belongs_to_stm = bool((self.player >> bit) & 1)
        if piece_belongs_to_stm:
            return Cell.RED if self.side_to_move == 0 else Cell.YELLOW
        else:
            return Cell.RED if self.side_to_move == 1 else Cell.YELLOW

    def __str__(self) -> str:
        rows: list[str] = []
        for row in range(self.height - 1, -1, -1):
            cells: list[str] = []
            for col in range(self.width):
                c = self.cell_at(col, row)
                if c == Cell.EMPTY:
                    cells.append("·")
                elif c == Cell.RED:
                    cells.append(Colors.red("●"))
                else:
                    cells.append(Colors.yellow("●"))
            rows.append(" " + "  ".join(cells))
        col_numbers = "  ".join(str(c) for c in range(self.width))
        rows.append(" " + col_numbers)
        return "\n".join(rows)

    def __repr__(self) -> str:
        return (
            f"Board(width={self.width}, height={self.height}, "
            f"player=0x{self.player:016X}, mask=0x{self.mask:016X}, ply={self.ply})"
        )

    def _alignment(self, pos: int) -> bool:
        """Return True if bitmask *pos* contains a 4-in-a-row."""
        h1 = self.height + 1

        # horizontal
        m = pos & (pos >> h1)
        if m & (m >> (2 * h1)):
            return True

        # diagonal /
        m = pos & (pos >> self.height)
        if m & (m >> (2 * self.height)):
            return True

        # diagonal \
        m = pos & (pos >> (h1 + 1))
        if m & (m >> (2 * (h1 + 1))):
            return True

        # vertical
        m = pos & (pos >> 1)
        if m & (m >> 2):
            return True

        return False
