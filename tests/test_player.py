"""
tests/test_player.py
~~~~~~~~~~~~~~~~~~~~
Unit tests for connect4.player.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

SRC = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC))

from connect4.board import Board
from connect4.player import AIPlayer, HumanPlayer, Player, RandomPlayer

@pytest.mark.unit
class TestPlayer:
    def test_repr_contains_class_and_name(self) -> None:
        p = RandomPlayer(name="Bob")
        assert "RandomPlayer" in repr(p)
        assert "Bob" in repr(p)

    def test_symbol_stored(self) -> None:
        p = RandomPlayer(name="X", symbol="★")
        assert p.symbol == "★"

    def test_player_is_abstract(self) -> None:
        """Instantiating Player directly must fail."""
        with pytest.raises(TypeError):
            Player("x", "x")


@pytest.mark.unit
class TestRandomPlayer:
    def test_choose_move_returns_legal_column(self) -> None:
        p = RandomPlayer(seed=42)
        board = Board()
        col = p.choose_move(board)
        assert col in board.legal_moves()

    def test_choose_move_same_seed_is_deterministic(self) -> None:
        board = Board()
        col1 = RandomPlayer(seed=7).choose_move(board)
        col2 = RandomPlayer(seed=7).choose_move(board)
        assert col1 == col2

    def test_choose_move_different_seeds_may_differ(self) -> None:
        board = Board()
        cols = {RandomPlayer(seed=s).choose_move(board) for s in range(20)}
        assert len(cols) > 1

    def test_never_picks_illegal_column(self) -> None:
        """Fill col 0 fully, verify RandomPlayer never picks it."""
        board = Board()
        for _ in range(board.height):
            board = board.play(0)
            board = board.play(1)
        assert 0 not in board.legal_moves()
        for seed in range(50):
            assert RandomPlayer(seed=seed).choose_move(board) != 0

    def test_default_name(self) -> None:
        assert RandomPlayer().name == "Random"


@pytest.mark.unit
class TestHumanPlayer:
    def test_default_name(self) -> None:
        assert HumanPlayer().name == "Human"

    def test_choose_move_valid_input(self) -> None:
        board = Board()
        with patch("builtins.input", return_value="3"):
            col = HumanPlayer().choose_move(board)
        assert col == 3

    def test_reprompts_on_non_numeric_then_accepts(self) -> None:
        board = Board()
        inputs = iter(["abc", "O", "AAAA", "2", "O"])
        with patch("builtins.input", side_effect=inputs):
            with patch("builtins.print"):
                col = HumanPlayer().choose_move(board)
        assert col == 2

    def test_reprompts_on_illegal_column_then_accepts(self) -> None:
        board = Board()
        inputs = iter(["99", "8", "-1", "3", "-1"])
        with patch("builtins.input", side_effect=inputs):
            with patch("builtins.print"):
                col = HumanPlayer().choose_move(board)
        assert col == 3

    def test_repr(self) -> None:
        assert "Alice" in repr(HumanPlayer(name="Alice"))


@pytest.mark.unit
class TestAIPlayer:
    def _make_ai_return_ranking(self, ranking: list[tuple[int, object]]) -> AIPlayer:
        """Build an AIPlayer backed by a mock ProbeDB."""
        db = MagicMock()
        db.move_ranking.return_value = ranking
        return AIPlayer(db=db, name="TestAI")

    def test_choose_move_picks_from_best_outcome(self) -> None:
        from connect4.probe import Outcome

        ranking = [(1, Outcome.WIN), (2, Outcome.WIN), (3, Outcome.DRAW), (0, Outcome.LOSS)]
        ai = self._make_ai_return_ranking(ranking)
        board = Board()
        with patch("builtins.print"):
            chosen = {ai.choose_move(board) for _ in range(20)}
        assert chosen <= {1, 2}
        assert 0 not in chosen
        assert 3 not in chosen

    def test_choose_move_raises_when_no_legal_moves(self) -> None:
        db = MagicMock()
        db.move_ranking.return_value = []
        ai = AIPlayer(db=db)
        with pytest.raises(RuntimeError, match="No legal moves"):
            ai.choose_move(Board())

    def test_default_name(self) -> None:
        assert AIPlayer(db=MagicMock()).name == "AI"

    def test_print_analysis_shows_chosen_column(self) -> None:
        from connect4.probe import Outcome
        ranking = [(0, Outcome.WIN), (1, Outcome.LOSS)]
        ai = self._make_ai_return_ranking(ranking)
        with patch("builtins.print") as mock_print:
            ai.choose_move(Board())
        all_output = " ".join(str(c) for c in mock_print.call_args_list)
        assert "playing 0" in all_output
