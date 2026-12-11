"""Candidate move generator for the AI engine."""

from typing import List

from model.board_representation.board import Board
from model.board_representation.move import Move


class MoveGenerator:
    """Generates legal candidate moves from a given board state."""

    @staticmethod
    def generate_legal_moves(board: Board) -> List[Move]:
        """Generate all legal moves for the current board state, ordered center-first."""
        if board is None:
            return []

        size = board._size
        center = size // 2
        empty_coords: List[tuple[int, int]] = []

        for row in range(size):
            for col in range(size):
                if board.is_empty(row, col):
                    empty_coords.append((row, col))

        if len(empty_coords) == size*size:
            return [Move(center, center)]

        # Order moves closest to the center first to improve alpha-beta pruning
        empty_coords.sort(key=lambda pos: abs(pos[0] - center) + abs(pos[1] - center))
        return [Move(row, col) for row, col in empty_coords]
