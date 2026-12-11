"""Candidate move generator for the AI engine."""

from typing import List, Set

from model.board_representation.board import Board
from model.board_representation.move import Move


class MoveGenerator:
    """Generates legal candidate moves from a given board state."""

    # Maximum Chebyshev distance from any stone to consider a move relevant
    _MAX_MOVE_DISTANCE: int = 2

    @staticmethod
    def generate_legal_moves(board: Board) -> List[Move]:
        """Generate legal moves within distance <= 2 of any existing stone, ordered center-first."""
        if board is None:
            return []

        size = board._size
        center = size // 2

        stone_positions: Set[tuple[int, int]] = set()
        for row in range(size):
            for col in range(size):
                if not board.is_empty(row, col):
                    stone_positions.add((row, col))

        if not stone_positions:
            return [Move(center, center)]

        relevant_empty: Set[tuple[int, int]] = set()
        for row in range(size):
            for col in range(size):
                if board.is_empty(row, col):
                    if MoveGenerator._is_near_stone(row, col, stone_positions):
                        relevant_empty.add((row, col))

        empty_coords = sorted(
            relevant_empty,
            key=lambda pos: abs(pos[0] - center) + abs(pos[1] - center)
        )
        return [Move(row, col) for row, col in empty_coords]

    @staticmethod
    def _is_near_stone(row: int, col: int, stone_positions: Set[tuple[int, int]]) -> bool:
        """Check if (row, col) is within Chebyshev distance <= 2 of any stone."""
        dist = MoveGenerator._MAX_MOVE_DISTANCE
        for dr in range(-dist, dist + 1):
            for dc in range(-dist, dist + 1):
                sr, sc = row + dr, col + dc
                if (sr, sc) in stone_positions:
                    return True
        return False
