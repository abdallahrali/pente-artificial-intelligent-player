"""Minimax search with alpha-beta pruning for Pente AI."""

import time
from typing import List

from model.board_representation.board import Board
from model.board_representation.move import Move
from model.board_representation.stone import Stone
from service.ai_engine.heuristic_evaluator import HeuristicEvaluator
from service.ai_engine.move_generator import MoveGenerator
from service.game_rules.pente_rules import PenteRules


class SearchTimeout(Exception):
    """Raised when minimax exceeds the search deadline."""


class MinimaxAI:
    """Computes best moves using negamax search with alpha-beta pruning."""

    def __init__(self, time_limit: int = 5, search_depth: int = 4):
        """Initialize the AI with configuration parameters."""
        self.time_limit = time_limit
        self.search_depth = search_depth
        self._deadline = 0.0
        self._nodes = 0

    def find_best_move(self, board: Board, player: Stone, player_captures: int, otherplayer_captures: int) -> Move | None:
        """Search for the best move for the given player using iterative deepening."""
        self.player_captures = player_captures
        self.otherplayer_captures = otherplayer_captures

        legal_moves = MoveGenerator.generate_legal_moves(board)
        if not legal_moves:
            return None

        return self.iterative_deepening(board, player, legal_moves, self.search_depth)

    def iterative_deepening(self, board: Board, player: Stone, legal_moves: list[Move], max_depth: int) -> Move | None:
        """Loop over depths 1..max_depth, calling negamax at each, until time_limit expires."""
        self._deadline = time.monotonic() + self.time_limit
        self._nodes = 0
        best_move: Move | None = legal_moves[0]
        opponent = Stone.WHITE if player == Stone.BLACK else Stone.BLACK

        for depth in range(1, max_depth + 1):
            try:
                depth_best_move: Move | None = None
                depth_best_score = float('-inf')
                alpha = float('-inf')
                beta = float('inf')

                for move in legal_moves:
                    board.place_stone(move, player)
                    try:
                        score = -self.negamax(board, depth - 1, -beta, -alpha, opponent)
                    finally:
                        board.remove_stone(move.get_row(), move.get_col())

                    if score > depth_best_score:
                        depth_best_score = score
                        depth_best_move = move
                    alpha = max(alpha, depth_best_score)

                if depth_best_move is not None:
                    best_move = depth_best_move

            except SearchTimeout:
                break

        return best_move

    def minimax(self, board: Board, depth: int, alpha: float, beta: float, current_player: Stone, my_captures: int, opp_captures: int) -> float:
        self._nodes += 1
        if (self._nodes & 1023) == 0 and time.monotonic() >= self._deadline:
            raise SearchTimeout()

        new_board = board.copy()

        if depth == 0:
            return HeuristicEvaluator.evaluate_board(new_board, current_player, my_captures, opp_captures)

        legal_moves = MoveGenerator.generate_legal_moves(new_board)
        if not legal_moves:
            return HeuristicEvaluator.evaluate_board(new_board, current_player, my_captures, opp_captures)

        next_player = Stone.WHITE if current_player == Stone.BLACK else Stone.BLACK
        best_score = float('-inf')

        for move in legal_moves:
            captured = PenteRules.apply_captures(new_board, move, current_player)
            try:
                score = -self.minimax(new_board, depth - 1, -beta, -alpha, next_player, opp_captures, my_captures + captured)
            finally:
                new_board.remove_stone(move.get_row(), move.get_col())

            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
            if alpha >= beta:
                break

        return best_score
