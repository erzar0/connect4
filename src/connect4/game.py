"""
connect4.game
~~~~~~~~~~~~~
Game orchestration layer.

:class:`GameResult` – immutable record of how a game ended.
:class:`Game`       – drives the game loop, delegates I/O to players.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from connect4.board import Board, Cell
from connect4.player import Player


@dataclass(frozen=True)
class GameResult:
    """
    Immutable record of a completed game.

    Attributes:
        winner:    The winning player, or ``None`` on a draw.
        loser:     The losing player, or ``None`` on a draw.
        is_draw:   True if the game ended in a draw.
        move_log:  Sequence of columns played, in order.
        final_board: The terminal board state.
    """

    winner: Player | None
    loser: Player | None
    is_draw: bool
    move_log: tuple[int, ...]
    final_board: Board

    def summary(self, players: Sequence[Player]) -> str:
        """Return a human-readable one-line summary."""
        moves = len(self.move_log)
        if self.is_draw:
            names = " vs ".join(p.name for p in players)
            return f"Draw after {moves} moves ({names})"
        assert self.winner is not None
        return f"{self.winner.name} wins after {moves} moves!"


class Game:
    """
    Drives a Connect4 game between two players.

    Parameters
    ----------
    players:
        Exactly two :class:`Player` instances. ``players[0]`` moves
        first (RED), ``players[1]`` moves second (YELLOW).
    width, height:
        Board dimensions. Defaults to the standard 7 × 6.
    verbose:
        When True the board is printed after every move.
    """

    WIDTH_DEFAULT = 7
    HEIGHT_DEFAULT = 6

    def __init__(
        self,
        players: tuple[Player, Player],
        width: int = WIDTH_DEFAULT,
        height: int = HEIGHT_DEFAULT,
        *,
        verbose: bool = True,
    ) -> None:
        if len(players) != 2:
            raise ValueError("Exactly two players are required.")
        self._players = players
        self._width = width
        self._height = height
        self._verbose = verbose

    # ------------------------------------------------------------------ #
    # Public API                                                          #
    # ------------------------------------------------------------------ #

    def play(self) -> GameResult:
        """
        Run the full game and return :class:`GameResult`.

        The game loop:
        1. Print the board (if verbose).
        2. Ask the active player for a move.
        3. Apply the move.
        4. Check for terminal state.
        5. Switch active player.
        """
        board = Board(width=self._width, height=self._height)
        move_log: list[int] = []

        self._print_header()

        while not board.is_terminal():
            active = self._players[board.side_to_move]

            if self._verbose:
                print()
                self._print_board(board)
                print(f"\n  Turn {board.ply + 1}  ·  {active.name}'s move")

            col = active.choose_move(board)
            board = board.play(col)
            move_log.append(col)

        # ── terminal state reached ──────────────────────────────────── #
        if self._verbose:
            print()
            self._print_board(board)
            print()

        return self._build_result(board, move_log)

    # ------------------------------------------------------------------ #
    # Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _build_result(self, board: Board, move_log: list[int]) -> GameResult:
        if board.is_draw():
            return GameResult(
                winner=None,
                loser=None,
                is_draw=True,
                move_log=tuple(move_log),
                final_board=board,
            )
        # The *previous* player (opponent of STM) formed the winning alignment
        winner_index = 1 - board.side_to_move
        loser_index = board.side_to_move
        return GameResult(
            winner=self._players[winner_index],
            loser=self._players[loser_index],
            is_draw=False,
            move_log=tuple(move_log),
            final_board=board,
        )

    def _print_header(self) -> None:
        p1, p2 = self._players
        sep = "─" * 36
        print(f"\n{sep}")
        print(f"  Connect4  {self._width}×{self._height}")
        print(f"  \033[91m{p1.name}\033[0m (RED)  vs  \033[93m{p2.name}\033[0m (YELLOW)")
        print(sep)

    @staticmethod
    def _print_board(board: Board) -> None:
        print(board)
