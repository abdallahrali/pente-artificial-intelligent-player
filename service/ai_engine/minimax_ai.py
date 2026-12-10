"""Minimax search with alpha-beta pruning for Pente AI."""

from typing import List

from model.board_representation.board import Board
from model.board_representation.move import Move
from model.board_representation.stone import Stone


class MinimaxAI:
    """Computes best moves using minimax search with alpha-beta pruning."""

    search_depth: int = 0

    def find_best_move(self, board: Board, player: Stone, player_captures,  otherplayer_captures) -> Move:
        """Search for the best move for the given player."""
        pass

    def minimax(
        self,
        board: Board,
        depth: int,
        alpha: float,
        beta: float,
        maximizing: bool,
    ) -> float:
        """MiniMax evaluation with alpha-beta pruning."""
        pass
