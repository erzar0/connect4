"""
tests/test_game.py
~~~~~~~~~~~~~~~~~~
Unit tests for connect4.game.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

SRC = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC))

from connect4.board import Board
from connect4.game import Game, GameResult
from connect4.player import Player, RandomPlayer


def make_random_pair(seed1: int = 0, seed2: int = 1) -> tuple[RandomPlayer, RandomPlayer]:
    return RandomPlayer(name="R1", seed=seed1), RandomPlayer(name="R2", seed=seed2)


def play_silent(p1: Player, p2: Player) -> GameResult:
    return Game((p1, p2), verbose=False).play()


@pytest.mark.unit
class TestGameResult:
    def _make_result(self, *, is_draw: bool) -> tuple[GameResult, RandomPlayer, RandomPlayer]:
        p1, p2 = make_random_pair()
        move_log = (3, 3, 3, 3)
        board = Board()
        if is_draw:
            result = GameResult(winner=None, loser=None, is_draw=True,
                                move_log=move_log, final_board=board)
        else:
            result = GameResult(winner=p1, loser=p2, is_draw=False,
                                move_log=move_log, final_board=board)
        return result, p1, p2

    def test_draw_summary(self) -> None:
        result, p1, p2 = self._make_result(is_draw=True)
        s = result.summary([p1, p2])
        assert "Draw" in s
        assert str(len(result.move_log)) in s

    def test_win_summary(self) -> None:
        result, p1, p2 = self._make_result(is_draw=False)
        s = result.summary([p1, p2])
        assert p1.name in s
        assert "wins" in s

    def test_frozen(self) -> None:
        result, _, _ = self._make_result(is_draw=True)
        with pytest.raises((AttributeError, TypeError)):
            result.is_draw = False

    def test_move_log_is_tuple(self) -> None:
        result, _, _ = self._make_result(is_draw=False)
        assert isinstance(result.move_log, tuple)


@pytest.mark.unit
class TestGame:
    def test_requires_two_players(self) -> None:
        p = RandomPlayer()
        with pytest.raises(ValueError, match="two players"):
            Game((p,))

    def test_play_returns_game_result(self) -> None:
        result = play_silent(*make_random_pair(0, 1))
        assert isinstance(result, GameResult)

    def test_result_is_win_or_draw(self) -> None:
        result = play_silent(*make_random_pair(0, 1))
        assert result.is_draw or result.winner is not None

    def test_winner_and_loser_consistent(self) -> None:
        result = play_silent(*make_random_pair(2, 3))
        if result.is_draw:
            assert result.winner is None
            assert result.loser is None
        else:
            assert result.winner is not None
            assert result.loser is not None
            assert result.winner is not result.loser

    def test_move_log_length_matches_ply(self) -> None:
        result = play_silent(*make_random_pair(4, 5))
        assert len(result.move_log) == result.final_board.ply

    def test_final_board_is_terminal(self) -> None:
        result = play_silent(*make_random_pair(6, 7))
        assert result.final_board.is_terminal()

    def test_winner_is_one_of_the_players(self) -> None:
        p1, p2 = make_random_pair(8, 9)
        result = play_silent(p1, p2)
        if not result.is_draw:
            assert result.winner in (p1, p2)
            assert result.loser in (p1, p2)

    def test_game_over_at_vertical_win(self) -> None:
        """p1 always plays col 0, p2 always plays col 1 → p1 wins vertically."""
        col0 = MagicMock(spec=Player)
        col0.name = "AlwaysCol0"
        col0.choose_move.return_value = 0
        col1 = MagicMock(spec=Player)
        col1.name = "AlwaysCol1"
        col1.choose_move.return_value = 1
        result = Game((col0, col1), verbose=False).play()
        assert not result.is_draw
        assert result.winner is col0
        assert result.loser is col1
        assert result.final_board.ply == 7  # 4 RED + 3 YELLOW

    def test_verbose_prints_board(self, capsys) -> None:
        p1, p2 = make_random_pair(10, 11)
        Game((p1, p2), verbose=True).play()
        out = capsys.readouterr().out
        assert "Connect4" in out
        assert "0  1  2" in out

    def test_silent_suppresses_board_and_turns(self, capsys) -> None:
        p1, p2 = make_random_pair(12, 13)
        Game((p1, p2), verbose=False).play()
        out = capsys.readouterr().out
        assert "·" not in out
        assert "Turn" not in out
