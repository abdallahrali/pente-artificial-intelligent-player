"""Candidate move generator for the AI engine."""

from typing import List

from model.board_representation.board import Board
from model.board_representation.move import Move


class MoveGenerator:
    """Generates legal candidate moves from a given board state."""

    def generate_legal_moves(self, board: Board) -> List[Move]:
        """Generate all legal moves for the current board state."""
        pass
