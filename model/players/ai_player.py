"""AI player implementation backed by MinimaxAI."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from model.players.player import Player

if TYPE_CHECKING:
    from model.board_representation.board import Board
    from model.board_representation.move import Move
    from model.board_representation.stone import Stone
    from service.ai_engine.heuristic_evaluator import HeuristicEvaluator
    from service.ai_engine.minimax_ai import MinimaxAI


class AIPlayer(Player):
    """Represents an AI-controlled Pente player."""

    def __init__(
        self,
        name,
        color: Stone,
        ai: Optional[MinimaxAI] = None,
        captured_pairs: int = 0,
        evaluator: Optional[HeuristicEvaluator] = None,
    ) -> None:
        """Initialize an AI player linked to a MinimaxAI engine."""
        super().__init__(name, color, captured_pairs)
        if ai is None and evaluator is not None:
            from service.ai_engine.minimax_ai import MinimaxAI

            ai = MinimaxAI(evaluator=evaluator)
        self._ai = ai

    def make_move(self, board: Board, other_player: Player) -> Optional[Move]:
        """Compute and return the best move using MinimaxAI."""
        if self._ai is None:
            return None
        return self._ai.find_best_move(board, self._color, self.get_captured_pairs(), other_player.get_captured_pairs())
