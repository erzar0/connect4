"""
tests/test_probe.py
~~~~~~~~~~~~~~~~~~~
Tests for connect4.probe (Outcome, ProbeDB).

Structure
---------
TestOutcome    – pure enum logic, no DB needed (marked 'unit')
TestProbeDB    – integration tests against the strong solution files (marked 'integration')

The integration tests require the .bin files to be present at either
  STRONG_SOLUTION_DIR env var or assets/solution/ (default).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC))

from connect4.board import Board
from connect4.probe import Outcome, ProbeDB, SolverError

_STRONG_SOLUTION_DIR = Path(__file__).parent.parent / "assets" / "solution"
SOLUTION_DIR = Path(os.environ.get("STRONG_SOLUTION_DIR", _STRONG_SOLUTION_DIR))
HAS_SOLUTION = SOLUTION_DIR.is_dir()

requires_db = pytest.mark.skipif(
    not HAS_SOLUTION,
    reason=f"Solution folder not found: {SOLUTION_DIR}  (set STRONG_SOLUTION_DIR env var)",
)

@pytest.fixture(scope="session")
def db() -> ProbeDB:
    if not HAS_SOLUTION:
        pytest.skip(f"Solution folder not found: {SOLUTION_DIR}")
    with ProbeDB(folder=SOLUTION_DIR) as probe_db:
        yield probe_db

@pytest.mark.unit
class TestOutcome:
    def test_values(self) -> None:
        assert Outcome.WIN  ==  1
        assert Outcome.DRAW ==  0
        assert Outcome.LOSS == -1
        assert Outcome.UNKNOWN == 127

    def test_invert_win_gives_loss(self) -> None:
        assert Outcome.WIN.invert() == Outcome.LOSS

    def test_invert_loss_gives_win(self) -> None:
        assert Outcome.LOSS.invert() == Outcome.WIN

    def test_invert_draw_is_identity(self) -> None:
        assert Outcome.DRAW.invert() == Outcome.DRAW

    def test_invert_unknown_is_identity(self) -> None:
        assert Outcome.UNKNOWN.invert() == Outcome.UNKNOWN

    def test_str(self) -> None:
        assert str(Outcome.WIN)     == "Win"
        assert str(Outcome.DRAW)    == "Draw"
        assert str(Outcome.LOSS)    == "Loss"
        assert str(Outcome.UNKNOWN) == "Unknown"

    def test_ordering(self) -> None:
        assert Outcome.LOSS < Outcome.DRAW < Outcome.WIN

@pytest.mark.integration
@requires_db
class TestProbeDB:

    def test_is_open_after_enter(self, db: ProbeDB) -> None:
        assert db.is_open

    def test_root_is_first_player_win(self, db: ProbeDB) -> None:
        """Standard 7×6 Connect4: first player wins with perfect play."""
        assert db.query(Board()) == Outcome.WIN

    def test_best_moves_returns_all_columns_at_root(self, db: ProbeDB) -> None:
        ranked = db.move_ranking(Board())
        cols = sorted(col for col, _ in ranked)
        assert cols == [0, 1, 2, 3, 4, 5, 6]

    def test_best_moves_contains_all_columns(self, db: ProbeDB) -> None:
        ranked = db.move_ranking(Board())
        cols = [col for col, _ in ranked]
        assert set(cols) == set(range(7))

    def test_best_moves_consistency_with_query(self, db: ProbeDB) -> None:
        """
        For every legal move at root: the outcome reported by best_moves()
        must be the inverse of what query() returns on the next board.
        """
        root = Board()
        for col, reported_outcome in db.move_ranking(root):
            next_board = root.play(col)
            raw_outcome = db.query(next_board)
            expected = reported_outcome.invert()
            assert raw_outcome == expected, (
                f"col={col}: best_moves→{reported_outcome}, "
                f"query(next)→{raw_outcome} (expected {expected})"
            )

    def test_centre_column_is_best_opening(self, db: ProbeDB) -> None:
        """Column 3 (centre) should not be a losing move at root."""
        ranked = db.move_ranking(Board())
        outcomes = dict(ranked)
        # Col 3 is the strongest opening; it must not be a LOSS
        assert outcomes[3] != Outcome.LOSS

    def test_winning_reply_exists_after_bad_opening(self, db: ProbeDB) -> None:
        """After Red plays a non-winning col=1, Yellow has at least one win."""
        board = Board().play(1)
        ranked = db.move_ranking(board)
        winning_cols = [c for c, o in ranked if o == Outcome.WIN]
        assert len(winning_cols) > 0

    def test_full_column_not_in_best_moves(self, db: ProbeDB) -> None:
        """After filling column 3, it must not appear in best_moves."""
        board = Board()
        for _ in range(6):              # 6 rows → col 3 full
            board = board.play(3)
        ranking = db.move_ranking(board)
        cols = [c for c, _ in ranking]
        assert 3 not in cols

    def test_no_best_moves_when_no_legal_moves(self, db: ProbeDB) -> None:
        """When legal_moves() is empty, best_moves() must return []."""
        # Fill ALL 42 cells by setting mask = board_mask directly.
        # Use a dummy player value — we just need is_legal to return False everywhere.
        b = Board()
        full_mask = b.board_mask
        full_board = Board(width=7, height=6, player=0, mask=full_mask)
        assert full_board.legal_moves() == []
        assert db.move_ranking(full_board) == []

    def test_ply7_outcome_is_known(self, db: ProbeDB) -> None:
        """A position at ply 7 (covered by DB) returns a WIN outcome."""
        board = Board()
        for col in [3, 2, 3, 2, 3, 2, 1]:
            board = board.play(col)
        assert board.ply == 7
        outcome = db.query(board)
        ranking = db.move_ranking(board)
        assert outcome == Outcome.WIN

    def test_query_after_sequence_is_known(self, db: ProbeDB) -> None:
        """Probe a mid-game position reached by a known move sequence.

        After [1, 3, 1, 3, 1, 3]: Red has 3 in col-1, Yellow has 3 in col-3.
        The solver returns a known WIN outcome for this position.
        """
        board = Board()
        for col in [1, 3, 1, 3, 1, 3]:
            board = board.play(col)
        outcome = db.query(board)
        assert outcome == Outcome.WIN

    def test_ply10_outcome_is_known(self, db: ProbeDB) -> None:
        """A position at ply 10 (covered by DB) returns a LOSS outcome."""
        board = Board()
        for col in [3, 2, 3, 2, 3, 2, 1, 2, 1, 1]:
            board = board.play(col)
        assert board.ply == 10
        outcome = db.query(board)
        assert outcome == Outcome.LOSS
    
    def test_ply11_outcome_is_unknown(self, db: ProbeDB) -> None:
        """A position at ply 11 (not covered by DB) returns an UNKNOWN outcome."""
        board = Board()
        for col in [3, 2, 3, 2, 3, 2, 1, 5, 1, 3, 1]:
            board = board.play(col)
        assert board.ply == 11
        outcome = db.query(board)
        assert outcome == Outcome.UNKNOWN
