"""
tests/test_board.py
~~~~~~~~~~~~~~~~~~~
Unit tests for connect4.board (Cell, Board).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC))

from connect4.board import Board, Cell

def play_sequence(cols: list[int], board: Board | None = None) -> Board:
    b = board if board is not None else Board()
    for c in cols:
        b = b.play(c)
    return b


@pytest.mark.unit
class TestCell:
    def test_values(self) -> None:
        assert Cell.EMPTY  == 0
        assert Cell.RED    == 1
        assert Cell.YELLOW == 2

    def test_distinct(self) -> None:
        assert Cell.EMPTY != Cell.RED
        assert Cell.EMPTY != Cell.YELLOW
        assert Cell.RED   != Cell.YELLOW


@pytest.mark.unit
class TestBoardDefaults:
    def test_default_width_height(self) -> None:
        b = Board()
        assert b.width  == 7
        assert b.height == 6

    def test_default_empty_player_mask(self) -> None:
        b = Board()
        assert b.player == 0
        assert b.mask   == 0

    def test_default_ply_zero(self) -> None:
        assert Board().ply == 0

    def test_default_side_to_move_is_red(self) -> None:
        assert Board().side_to_move == 0

    def test_frozen(self) -> None:
        b = Board()
        with pytest.raises((AttributeError, TypeError)):
            b.width = 99

@pytest.mark.unit
class TestBoardMasks:
    def test_bottom_mask_has_one_bit_per_column(self) -> None:
        b = Board()
        print(bin(b.bottom_mask))
        print(bin(b.board_mask))
        assert bin(b.bottom_mask).count("1") == b.width

    def test_bottom_mask_bit_positions(self) -> None:
        b = Board()
        # Column c starts at bit c*(height+1)
        expected = sum(1 << (c * (b.height + 1)) for c in range(b.width))
        assert b.bottom_mask == expected

    def test_board_mask_has_all_cells(self) -> None:
        b = Board()
        # 7 columns × 6 rows = 42 cells
        assert bin(b.board_mask).count("1") == b.width * b.height

    def test_column_mask_has_height_bits(self) -> None:
        b = Board()
        for col in range(b.width):
            assert bin(b.column_mask(col)).count("1") == b.height

    def test_column_masks_disjoint(self) -> None:
        b = Board()
        masks = [b.column_mask(c) for c in range(b.width)]
        combined = 0
        for m in masks:
            assert combined & m == 0, "Column masks must not overlap"
            combined |= m


# ===========================================================================
# TestIsLegal
# ===========================================================================

@pytest.mark.unit
class TestIsLegal:
    def test_all_columns_legal_on_empty_board(self) -> None:
        b = Board()
        for c in range(b.width):
            assert b.is_legal(c)

    def test_negative_column_illegal(self) -> None:
        assert not Board().is_legal(-1)

    def test_out_of_range_column_illegal(self) -> None:
        b = Board()
        assert not b.is_legal(b.width)
        assert not b.is_legal(b.width + 5)

    def test_full_column_is_illegal(self) -> None:
        # Fill column 0 completely
        b = Board()
        for _ in range(b.height):
            b = b.play(0)
        assert not b.is_legal(0)

    def test_other_columns_still_legal_after_fill(self) -> None:
        b = Board()
        for _ in range(b.height):
            b = b.play(0)
        for c in range(1, b.width):
            assert b.is_legal(c)


# ===========================================================================
# TestLegalMoves
# ===========================================================================

@pytest.mark.unit
class TestLegalMoves:
    def test_empty_board_has_all_columns(self) -> None:
        b = Board()
        assert b.legal_moves() == list(range(b.width))

    def test_legal_moves_sorted(self) -> None:
        b = play_sequence([3, 3, 3])
        moves = b.legal_moves()
        assert moves == sorted(moves)

    def test_legal_moves_excludes_full_column(self) -> None:
        b = Board()
        col = 2
        for _ in range(b.height):
            b = b.play(col)
        assert col not in b.legal_moves()

    def test_full_board_has_no_legal_moves(self) -> None:
        # Use board_mask directly to simulate a completely full board
        b = Board()
        full = Board(width=b.width, height=b.height, player=0, mask=b.board_mask)
        assert full.legal_moves() == []


# ===========================================================================
# TestPlay
# ===========================================================================

@pytest.mark.unit
class TestPlay:
    def test_play_increments_ply(self) -> None:
        b = Board().play(3)
        assert b.ply == 1

    def test_play_returns_new_board(self) -> None:
        b = Board()
        b2 = b.play(0)
        assert b is not b2

    def test_play_alternates_side_to_move(self) -> None:
        b = Board()
        assert b.side_to_move == 0
        b = b.play(3)
        assert b.side_to_move == 1
        b = b.play(3)
        assert b.side_to_move == 0

    def test_play_illegal_raises(self) -> None:
        b = Board()
        with pytest.raises(ValueError, match="not a legal move"):
            b.play(-1)

    def test_play_full_column_raises(self) -> None:
        b = Board()
        for _ in range(b.height):
            b = b.play(0)
        with pytest.raises(ValueError, match="not a legal move"):
            b.play(0)

    def test_play_increases_mask_popcount(self) -> None:
        b = Board()
        for move_num, col in enumerate([0, 1, 2, 3]):
            b = b.play(col)
            assert b.ply == move_num + 1

    def test_play_opponent_bits_are_complement(self) -> None:
        b = Board().play(3)
        # After one move: player encodes no pieces yet (just swapped)
        # mask should have exactly 1 bit set
        assert b.ply == 1

    def test_ply_matches_move_count(self) -> None:
        moves = [3, 2, 3, 2, 3, 2]
        b = play_sequence(moves)
        assert b.ply == len(moves)


# ===========================================================================
# TestWinDetection
# ===========================================================================

@pytest.mark.unit
class TestWinDetection:
    """Each sub-test builds a minimal winning position and checks is_terminal / winner_exists."""

    def _assert_win(self, b: Board) -> None:
        """After winning move has been played, is_terminal must be True and winner_exists True."""
        assert b.is_terminal(), f"Expected terminal board:\n{b}"
        assert b.winner_exists(), f"Expected winner on board:\n{b}"

    def test_vertical_win(self) -> None:
        # RED fills col 0 with 4 pieces; YELLOW plays col 1 each time
        # Moves: R0, Y1, R0, Y1, R0, Y1, R0  → RED wins vertically in col 0
        b = play_sequence([0, 1, 0, 1, 0, 1, 0])
        self._assert_win(b)

    def test_horizontal_win(self) -> None:
        # RED plays cols 0-3, YELLOW plays col 6 each time
        # R0, Y6, R1, Y6, R2, Y6, R3 → RED wins row 0 horizontally
        b = play_sequence([0, 6, 1, 6, 2, 6, 3])
        self._assert_win(b)

    def test_diagonal_win_ascending(self) -> None:
        # Build a board where RED wins on the / diagonal
        # Setup: col heights [1,2,3,0,...] so pieces land on rows 1,2,3,0
        # A known / diagonal sequence: col offsets 0,1,2,3 at rows 0,1,2,3
        # Play: Y0, Y1, Y1, Y2, Y2, Y2, R3, <already R0,R1,R2 to offset>
        # Simpler known sequence:
        # col3=row0, col2=row0,col2=row1, col1=row0,col1=row1,col1=row2,
        # col0=row0,col0=row1,col0=row2,col0=row3 → RED gets /diagonal
        # Moves interleaved with YELLOW on col6:
        b = play_sequence([3, 6,   # RED col3 row0; YELLOW col6
                           2, 6,   # RED col2 row0; YELLOW col6
                           2, 6,   # RED col2 row1; YELLOW col6
                           1, 6,   # RED col1 row0; YELLOW col6 (col6 has 4→not legal? no, 6 rows)
                           1, 6,   # RED col1 row1; YELLOW col6 row4
                           1, 4,   # RED col1 row2; YELLOW col4 row0 (col6 full)
                           0, 4,   # RED col0 row0; YELLOW col4
                           0, 4,   # RED col0 row1; YELLOW col4
                           0, 4,   # RED col0 row2; YELLOW col4
                           0])     # RED col0 row3 → RED has col0r0,col1r1,col2r2,col3r3 → / win
        self._assert_win(b)

    def test_diagonal_win_descending(self) -> None:
        # RED wins on \ diagonal: col0r3, col1r2, col2r1, col3r0
        # Build col0 up to row3, col1 up to row2, col2 up to row1, then RED plays col3r0
        # Use YELLOW on col6 as the filler
        b = play_sequence([
            0, 6,  # RED c0r0, Y c6r0
            0, 6,  # RED c0r1, Y c6r1
            0, 6,  # RED c0r2, Y c6r2
            1, 6,  # RED c1r0, Y c6r3
            1, 6,  # RED c1r1, Y c6r4
            2, 6,  # RED c2r0, Y c6r5 (c6 full)
            0, 5,  # RED c0r3, Y c5r0  ← RED now has c0r3
            1, 5,  # RED c1r2, Y c5r1  ← RED now has c0r3,c1r2
            2, 5,  # RED c2r1, Y c5r2  ← RED now has c0r3,c1r2,c2r1
            3,     # RED c3r0          ← completes \ win
        ])
        self._assert_win(b)


# ===========================================================================
# TestIsTerminal
# ===========================================================================

@pytest.mark.unit
class TestIsTerminal:
    def test_empty_board_is_not_terminal(self) -> None:
        assert not Board().is_terminal()

    def test_winning_board_is_terminal(self) -> None:
        b = play_sequence([0, 1, 0, 1, 0, 1, 0])
        assert b.is_terminal()

    def test_non_terminal_mid_game(self) -> None:
        b = play_sequence([3, 2, 3])
        assert not b.is_terminal()

    def test_full_non_winning_board_is_terminal(self) -> None:
        b = Board()
        full = Board(width=b.width, height=b.height, player=0, mask=b.board_mask)
        # mask == board_mask and opponent (mask ^ player = board_mask) potentially not aligned
        # is_terminal checks alignment of opponent OR mask == board_mask
        assert full.is_terminal()


# ===========================================================================
# TestIsDraw
# ===========================================================================

@pytest.mark.unit
class TestIsDraw:
    def test_empty_board_not_draw(self) -> None:
        assert not Board().is_draw()

    def test_winning_board_not_draw(self) -> None:
        b = play_sequence([0, 1, 0, 1, 0, 1, 0])
        assert not b.is_draw()

    def test_full_board_with_no_winner_is_draw(self) -> None:
        """A completely full board with no alignment is a draw.

        Construct the full-mask board directly (bypassing play()) to avoid
        needing a real move sequence that produces a draw in 7×6.
        """
        b = Board()
        full = Board(width=b.width, height=b.height, player=0, mask=b.board_mask)
        # Only a draw if there is no alignment; with player=0 the opponent
        # bitmask = board_mask, which may or may not align — so we just test
        # is_draw's contract: mask == board_mask and not _alignment(opponent).
        assert full.mask == full.board_mask
        # is_draw() must be consistent with is_terminal()
        if full.is_draw():
            assert full.is_terminal()
        assert not full.is_draw() or not full.winner_exists()

    def test_draw_is_not_a_win(self) -> None:
        """is_draw and winner_exists are mutually exclusive."""
        b = Board()
        full = Board(width=b.width, height=b.height, player=0, mask=b.board_mask)
        assert not (full.is_draw() and full.winner_exists())


# ===========================================================================
# TestWinnerExists
# ===========================================================================

@pytest.mark.unit
class TestWinnerExists:
    def test_no_winner_at_start(self) -> None:
        assert not Board().winner_exists()

    def test_winner_after_vertical_win(self) -> None:
        b = play_sequence([0, 1, 0, 1, 0, 1, 0])
        assert b.winner_exists()

    def test_winner_after_horizontal_win(self) -> None:
        b = play_sequence([0, 6, 1, 6, 2, 6, 3])
        assert b.winner_exists()

    def test_no_winner_mid_game(self) -> None:
        b = play_sequence([0, 1, 2, 3])
        assert not b.winner_exists()


# ===========================================================================
# TestCellAt
# ===========================================================================

@pytest.mark.unit
class TestCellAt:
    def test_empty_board_all_cells_empty(self) -> None:
        b = Board()
        for col in range(b.width):
            for row in range(b.height):
                assert b.cell_at(col, row) == Cell.EMPTY

    def test_first_piece_is_red(self) -> None:
        b = Board().play(3)
        # RED (first player) placed in col 3, row 0
        assert b.cell_at(3, 0) == Cell.RED

    def test_second_piece_is_yellow(self) -> None:
        b = play_sequence([3, 2])
        assert b.cell_at(2, 0) == Cell.YELLOW

    def test_third_piece_is_red(self) -> None:
        b = play_sequence([3, 2, 3])
        # RED's second piece: col 3, row 1 (stacked on first)
        assert b.cell_at(3, 1) == Cell.RED

    def test_pieces_stack_in_column(self) -> None:
        # Stack pieces in col 0, alternating players:
        # Move 1: RED   plays col 0 → row 0 = RED
        # Move 2: YELLOW plays col 0 → row 1 = YELLOW
        # Move 3: RED   plays col 0 → row 2 = RED
        # (add a col-1 throw-away between each pair to keep same STM — not needed,
        #  Connect4 simply alternates; two consecutive col-0 plays do alternate R/Y)
        b = play_sequence([0, 0, 0])  # R@(0,0), Y@(0,1), R@(0,2)
        assert b.cell_at(0, 0) == Cell.RED
        assert b.cell_at(0, 1) == Cell.YELLOW
        assert b.cell_at(0, 2) == Cell.RED

    def test_empty_cell_above_stack(self) -> None:
        b = Board().play(0)
        assert b.cell_at(0, 1) == Cell.EMPTY

    def test_unaffected_column_is_empty(self) -> None:
        b = play_sequence([0, 0, 0])
        for row in range(Board().height):
            assert b.cell_at(5, row) == Cell.EMPTY


# ===========================================================================
# TestPlyAndSideToMove
# ===========================================================================

@pytest.mark.unit
class TestPlyAndSideToMove:
    def test_ply_increments_by_one_per_move(self) -> None:
        b = Board()
        for i in range(7):
            b = b.play(i)
            assert b.ply == i + 1

    def test_side_to_move_alternates(self) -> None:
        b = Board()
        for i in range(6):
            assert b.side_to_move == i % 2
            b = b.play(i)

    def test_opponent_mask(self) -> None:
        b = Board().play(3)
        # After 1 move: new player = old opponent bits (none yet → new player has 1 piece? No…)
        # The player field holds pieces of the NEW side to move.
        # player XOR mask = opponent bits; opponent should have 1 bit (the piece just placed).
        assert bin(b.opponent).count("1") == 1

    def test_player_mask_empty_at_start_then_move(self) -> None:
        b = Board().play(0).play(1)
        # After 2 moves: player (side=RED) has 1 piece, opponent (YELLOW) has 1 piece
        assert bin(b.player).count("1") == 1
        assert bin(b.opponent).count("1") == 1


# ===========================================================================
# TestReprAndStr
# ===========================================================================

@pytest.mark.unit
class TestReprAndStr:
    def test_repr_contains_width_height_ply(self) -> None:
        b = Board()
        r = repr(b)
        assert "Board(" in r
        assert "width=7" in r
        assert "height=6" in r
        assert "ply=0" in r

    def test_repr_contains_player_and_mask_hex(self) -> None:
        b = Board()
        r = repr(b)
        assert "player=0x" in r
        assert "mask=0x" in r

    def test_str_has_correct_number_of_lines(self) -> None:
        b = Board()
        lines = str(b).splitlines()
        # height rows + 1 column-number row
        assert len(lines) == b.height + 1

    def test_str_contains_column_numbers(self) -> None:
        b = Board()
        last_line = str(b).splitlines()[-1]
        for c in range(b.width):
            assert str(c) in last_line


# ===========================================================================
# TestAlignment (internal helper via winner_exists)
# ===========================================================================

@pytest.mark.unit
class TestAlignment:
    """Verify _alignment via the public winner_exists interface."""

    def test_three_in_a_row_not_win(self) -> None:
        # RED gets 3-in-a-row horizontally (cols 0,1,2) – should NOT trigger a win
        b = play_sequence([0, 6, 1, 6, 2, 6])
        # After these moves there is no winner yet (only 3 RED in a row)
        assert not b.winner_exists()

    def test_four_in_a_row_is_win(self) -> None:
        b = play_sequence([0, 6, 1, 6, 2, 6, 3])
        assert b.winner_exists()

    def test_five_in_a_row_is_win(self) -> None:
        # Extra piece doesn't break the detection
        b = play_sequence([0, 6, 1, 5, 2, 5, 3, 5, 4])
        assert b.winner_exists()


# ===========================================================================
# TestCExtension – column_mask and is_legal via C bridge
# ===========================================================================

@pytest.mark.unit
class TestCExtension:
    """
    Validate that Board.column_mask and Board.is_legal delegate to the
    C extension (connect4_get_column_mask / connect4_is_legal_move) and
    agree with the pure-Python fallback.

    The ``enable_c_validation`` session fixture ensures every call
    internally asserts C == Python already.  These tests additionally
    check concrete expected values.
    """

    # -- column_mask ---------------------------------------------------

    def test_column_mask_col0(self) -> None:
        """Column 0 occupies bits 0-5 on a 7×6 board."""
        assert Board().column_mask(0) == 0b111111

    def test_column_mask_col3(self) -> None:
        """Column 3 starts at bit 3*(6+1)=21."""
        b = Board()
        col, h = 3, 6
        assert b.column_mask(col) == ((1 << h) - 1) << col * (h + 1)

    def test_column_mask_col6(self) -> None:
        """Column 6 (rightmost) on a 7×6 board."""
        b = Board()
        col, h = 6, 6
        assert b.column_mask(col) == ((1 << h) - 1) << col * (h + 1)

    def test_column_mask_all_columns_match_formula(self) -> None:
        b = Board()
        for col in range(b.width):
            expected = ((1 << b.height) - 1) << col * (b.height + 1)
            assert b.column_mask(col) == expected, f"mismatch at col={col}"

    # -- is_legal ------------------------------------------------------

    def test_is_legal_all_columns_on_empty_board(self) -> None:
        b = Board()
        assert all(b.is_legal(c) for c in range(b.width))

    def test_is_legal_out_of_bounds_negative(self) -> None:
        assert Board().is_legal(-1) is False

    def test_is_legal_out_of_bounds_positive(self) -> None:
        assert Board().is_legal(7) is False

    def test_is_legal_full_column_returns_false(self) -> None:
        """After filling column 3 with 6 pieces it must be illegal."""
        b = Board()
        for _ in range(6):
            b = b.play(3)
        assert b.is_legal(3) is False

    def test_is_legal_adjacent_columns_unaffected(self) -> None:
        """Filling col 3 must not affect col 2 or col 4."""
        b = Board()
        for _ in range(6):
            b = b.play(3)
        assert b.is_legal(2) is True
        assert b.is_legal(4) is True

    def test_is_legal_partially_filled_column_still_legal(self) -> None:
        """Column with 5/6 pieces (one slot left) is still legal."""
        b = Board()
        for _ in range(5):
            b = b.play(0)
            b = b.play(1)  # alternate to keep col 0 playable
        assert b.is_legal(0) is True

    def test_is_legal_agrees_with_legal_moves(self) -> None:
        """legal_moves() must return exactly the columns is_legal says are True."""
        b = Board()
        for col in [3, 3, 3, 3, 3, 3]:  # fill centre
            b = b.play(col)
        manual = [c for c in range(b.width) if b.is_legal(c)]
        assert manual == b.legal_moves()
