"""Board evaluation heuristics for the AI engine."""

from model.board_representation.board import Board
from model.board_representation.stone import Stone


class HeuristicEvaluator:
    """Scores board positions based on stone patterns and capture counts."""

    def evaluate_board(self, board: Board, player: Stone) -> float:
        """Evaluate the overall board score for the given player."""
        pass

    def evaluate_patterns(self, board: Board, player: Stone) -> float:
        """Evaluate stone pattern scores on the board."""
        pass

    def evaluate_captures(self, board: Board, player: Stone) -> float:
        """Evaluate potential capture scores on the board."""
        pass
