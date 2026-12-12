"""Pente game rules engine."""

from typing import Optional, Union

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

    @staticmethod
    def is_valid_move(board: Board, move: Move) -> bool:
        """Check if a move is legal on the given board."""
        if board is None or move is None:
            return False
        row, col = move.get_row(), move.get_col()
        if not board.in_bounds(row, col):
            return False
        if not board.is_empty(row, col):
            return False
        if PenteRules._is_board_empty(board):
            center = board._size // 2
            return row == center and col == center
        return True

    @staticmethod
    def _is_board_empty(board: Board) -> bool:
        """Return True when no stones have been placed on the board yet."""
        size = board._size
        for r in range(size):
            for c in range(size):
                if not board.is_empty(r, c):
                    return False
        return True

    @staticmethod
    def apply_captures(board: Board, move: Move, color: Stone) -> list[Move]:
        """Apply captures resulting from a move; returns list of captured positions as Moves for undo."""
        if board is None or move is None or color == Stone.EMPTY:
            return []

        row, col = move.get_row(), move.get_col()
        if not board.in_bounds(row, col):
            return []

        opponent = Stone.BLACK if color == Stone.WHITE else Stone.WHITE
        captured_moves: list[Move] = []

        for dr, dc in PenteRules._CAPTURE_DIRECTIONS:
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
                captured_moves.append(Move(r1, c1))
                captured_moves.append(Move(r2, c2))

        return captured_moves

    @staticmethod
    def check_winner(board: Board, player: Player, move: Move) -> bool:
        """Check if the given player has won the game."""
        if player is None:
            return False
        return PenteRules.check_capture_win(player) or PenteRules.check_five_in_row(board, player, move)

    @staticmethod
    def check_five_in_row(board: Board, player: Union[Player, Stone], move: Move) -> bool:
        """Check if the player has five in a row, scanning only around move when provided."""
        if board is None or player is None:
            return False

        color = player if isinstance(player, Stone) else player.get_color()
        if color == Stone.EMPTY:
            return False

        grid = board._grid
        size = board._size
        win_len = PenteRules._WIN_LINE_LENGTH
        row, col = move.get_row(), move.get_col()
        
        for dr, dc in PenteRules._LINE_DIRECTIONS:
            count = 1
            r, c = row + dr, col + dc
            while 0 <= r < size and 0 <= c < size and grid[r][c] == color:
                count += 1
                if count >= win_len:
                    return True
                r += dr
                c += dc

            r, c = row - dr, col - dc
            while 0 <= r < size and 0 <= c < size and grid[r][c] == color:
                count += 1
                if count >= win_len:
                    return True
                r -= dr
                c -= dc
        return False

    @staticmethod
    def check_capture_win(player: Player) -> bool:
        """Check if the player has won by capturing enough pairs."""
        if player is None:
            return False
        return player.get_captured_pairs() >= PenteRules._WIN_CAPTURE_PAIRS
