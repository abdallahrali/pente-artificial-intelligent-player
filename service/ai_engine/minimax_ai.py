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
    """Computes best moves using minimax search with alpha-beta pruning."""

    def __init__(
        self,
        evaluator,
        use_alpha_beta_pruning: bool = True,     
        time_limit: float = 1000.0,
        search_depth: int = 4,
    ):
        """Initialize the AI with configuration parameters."""
        self.time_limit = float(time_limit)
        self.search_depth = search_depth
        self.evaluator = evaluator
        self._deadline = 0.0
        self._nodes = 0
        self._stop_event = None
        self.use_alpha_beta_pruning = use_alpha_beta_pruning

    def find_best_move(self, board: Board, player: Stone, player_captures: int, opponent_captures: int) -> Move | None:
        """Search for the best move for the given player using iterative deepening."""
        self.player_captures = player_captures
        self.opponent_captures = opponent_captures

        legal_moves = MoveGenerator.generate_ai_moves(board, player, player_captures, opponent_captures)
        if not legal_moves:
            return None

        if len(legal_moves) == 1:
            return legal_moves[0]

        return self.iterative_deepening(board, player, legal_moves, self.search_depth)

    def iterative_deepening(self, board: Board, player: Stone, legal_moves: list[Move], max_depth: int) -> Move | None:
        """Loop over depths 1..max_depth, calling minimax at each, until time_limit expires."""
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
                    captured_moves: list[Move] = []
                    try:
                        captured_moves = PenteRules.apply_captures(board, move, player)
                        captured_pairs = len(captured_moves) // 2
                        new_my_captures = self.player_captures + captured_pairs
                        if (
                            new_my_captures >= PenteRules._WIN_CAPTURE_PAIRS
                            or PenteRules.check_five_in_row(board, player, move)
                        ):
                            score = self.evaluator.WEIGHT_COMPLETE_PENTE + depth
                        else:
                            score = -self.minimax(
                                board,
                                depth - 1,
                                -beta,
                                -alpha,
                                opponent,
                                self.opponent_captures,
                                new_my_captures,
                            )
                    finally:
                        for cap_move in captured_moves:
                            board.place_stone(cap_move, opponent)
                        board.remove_stone(move.get_row(), move.get_col())

                    if score > depth_best_score:
                        depth_best_score = score
                        depth_best_move = move
                    alpha = max(alpha, depth_best_score)

                    if depth_best_score >= self.evaluator.WEIGHT_COMPLETE_PENTE:
                        break

                if depth_best_move is not None:
                    best_move = depth_best_move

                if depth_best_score >= self.evaluator.WEIGHT_COMPLETE_PENTE:
                    break

            except SearchTimeout:
                break

        return best_move

    def minimax(self, board: Board, depth: int, alpha: float, beta: float, current_player: Stone, my_captures: int, opp_captures: int) -> float:
        self._nodes += 1
        if (self._nodes & 1023) == 0:
            if (self._stop_event is not None and self._stop_event.is_set()) or time.monotonic() >= self._deadline:
                raise SearchTimeout()


        if depth == 0:
            return self.evaluator.evaluate_board(board, current_player, my_captures, opp_captures)

        legal_moves = MoveGenerator.generate_ai_moves(board, current_player, my_captures, opp_captures)
        if not legal_moves:
            return self.evaluator.evaluate_board(board, current_player, my_captures, opp_captures)

        next_player = Stone.WHITE if current_player == Stone.BLACK else Stone.BLACK
        best_score = float('-inf')

        for move in legal_moves:
            board.place_stone(move, current_player)
            captured_moves: list[Move] = []
            try:
                captured_moves = PenteRules.apply_captures(board, move, current_player)
                captured_pairs = len(captured_moves) // 2
                new_my_captures = my_captures + captured_pairs
                if (
                    new_my_captures >= PenteRules._WIN_CAPTURE_PAIRS
                    or PenteRules.check_five_in_row(board, current_player, move)
                ):
                    score = self.evaluator.WEIGHT_COMPLETE_PENTE + depth
                else:
                    score = -self.minimax(
                        board,
                        depth - 1,
                        -beta,
                        -alpha,
                        opp_captures=new_my_captures,
                        my_captures=opp_captures,
                        current_player=next_player,
                    )
            finally:
                for cap_move in captured_moves:
                    board.place_stone(cap_move, next_player)
                board.remove_stone(move.get_row(), move.get_col())

            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
            if best_score >= self.evaluator.WEIGHT_COMPLETE_PENTE or (self.use_alpha_beta_pruning and alpha >= beta):
                break

        return best_score
