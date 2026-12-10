"""Pente game rules engine."""

from model.board_representation.board import Board
from model.board_representation.move import Move
from model.board_representation.stone import Stone
from model.players.player import Player


class PenteRules:
    """Enforces move legality, captures, and win conditions for Pente."""

    _CAPTURE_DIRECTIONS: tuple[tuple[int, int], ...] = (
        (-1, -1),
        (-1, 0),
        (-1, 1),
        (0, -1),
        (0, 1),
        (1, -1),
        (1, 0),
        (1, 1),
    )
    _LINE_DIRECTIONS: tuple[tuple[int, int], ...] = (
        (0, 1),
        (1, 0),
        (1, 1),
        (1, -1),
    )
    _WIN_LINE_LENGTH: int = 5
    _WIN_CAPTURE_PAIRS: int = 5  # 5 pairs = 10 captured stones

    def is_valid_move(self, board: Board, move: Move) -> bool:
        """Check if a move is legal on the given board."""
        if board is None or move is None:
            return False
        row, col = move.get_row(), move.get_col()
        if not board.in_bounds(row, col):
            return False
        return board.is_empty(row, col)

    def apply_captures(self, board: Board, move: Move, color: Stone) -> int:
        """Apply captures resulting from a move; returns number of pairs captured."""
        if board is None or move is None or color == Stone.EMPTY:
            return 0

        row, col = move.get_row(), move.get_col()
        if not board.in_bounds(row, col):
            return 0

        opponent = Stone.BLACK if color == Stone.WHITE else Stone.WHITE
        captured_pairs = 0

        for dr, dc in self._CAPTURE_DIRECTIONS:
            r1, c1 = row + dr, col + dc
            r2, c2 = row + 2 * dr, col + 2 * dc
            r3, c3 = row + 3 * dr, col + 3 * dc

            if not board.in_bounds(r3, c3):
                continue

            if (
                board.get_stone(r1, c1) == opponent
                and board.get_stone(r2, c2) == opponent
                and board.get_stone(r3, c3) == color
            ):
                board.remove_stone(r1, c1)
                board.remove_stone(r2, c2)
                captured_pairs += 1

        return captured_pairs

    def check_winner(self, board: Board, player: Player) -> bool:
        """Check if the given player has won the game."""
        if player is None:
            return False
        return self._check_capture_win(player) or self._check_five_in_row(board, player)

    def _check_five_in_row(self, board: Board, player: Player) -> bool:
        """Check if the player has five in a row."""
        if board is None or player is None:
            return False

        color = player.get_color()
        if color == Stone.EMPTY:
            return False

        size = board._size
        for row in range(size):
            for col in range(size):
                if board.get_stone(row, col) != color:
                    continue
                for dr, dc in self._LINE_DIRECTIONS:
                    end_r = row + (self._WIN_LINE_LENGTH - 1) * dr
                    end_c = col + (self._WIN_LINE_LENGTH - 1) * dc
                    if not board.in_bounds(end_r, end_c):
                        continue
                    if all(
                        board.get_stone(row + step * dr, col + step * dc) == color
                        for step in range(1, self._WIN_LINE_LENGTH)
                    ):
                        return True
        return False

    def _check_capture_win(self, player: Player) -> bool:
        """Check if the player has won by capturing enough pairs."""
        if player is None:
            return False
        return player.get_captured_pairs() >= self._WIN_CAPTURE_PAIRS
