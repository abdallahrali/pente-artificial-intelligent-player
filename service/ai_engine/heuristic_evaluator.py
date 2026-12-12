"""Abstract base class for Pente AI board evaluation heuristics."""

from __future__ import annotations

from abc import ABC, abstractmethod

from model.board_representation.board import Board
from model.board_representation.stone import Stone


class HeuristicEvaluator(ABC):
    """Strategy interface for scoring Pente board positions."""

    DIRECTIONS: tuple[tuple[int, int], ...] = (
        (0, 1),   
        (1, 0),   
        (1, 1),   
        (1, -1),  
    )

    WEIGHT_IMMEDIATE_THREAT_WIN = 95000
    WEIGHT_COMPLETE_PENTE = 100000

    CAPTURED_PAIRS_LOOKUP = [0, 200, 550, 1200, 3000, 100000]
    
    WEIGHT_EXPOSED_PAIR_BASE = 100
    WEIGHT_EXPOSED_PAIR_PER_CAP = 80
    WEIGHT_ACTIVE_CAPTURE_BASE = 80
    WEIGHT_ACTIVE_CAPTURE_PER_CAP = 70

    @staticmethod
    def _compute_bounding_box(board: Board) -> tuple[int, int, int, int] | None:
        """Return (min_r, max_r, min_c, max_c) of all stones on the board, or None if empty."""
        size = board._size
        grid = board._grid
        empty = Stone.EMPTY
        min_r, max_r = size, -1
        min_c, max_c = size, -1
        for r in range(size):
            row = grid[r]
            for c in range(size):
                if row[c] != empty:
                    if r < min_r:
                        min_r = r
                    if r > max_r:
                        max_r = r
                    if c < min_c:
                        min_c = c
                    if c > max_c:
                        max_c = c
        if max_r == -1:
            return None
        return min_r, max_r, min_c, max_c

    @staticmethod
    def evaluate_captures(
        board: Board,
        player: Stone,
        is_my_turn: bool,
        player_captures: int,
        opp_captures: int,
        bbox: tuple[int, int, int, int] | None = None,
    ) -> int:
        """Score cumulative captures and pair threats for player."""
        score = HeuristicEvaluator.CAPTURED_PAIRS_LOOKUP[min(player_captures, 5)]

        if bbox is None:
            bbox = HeuristicEvaluator._compute_bounding_box(board)
        if bbox is None:
            return score

        opp = Stone.BLACK if player is Stone.WHITE else Stone.WHITE
        empty = Stone.EMPTY
        size = board._size
        grid = board._grid
        min_r, max_r, min_c, max_c = bbox

        r_start = max(0, min_r - 3)
        r_end = min(size - 1, max_r)
        c_start = max(0, min_c - 3)
        c_end = min(size - 1, max_c + 3)

        for r in range(r_start, r_end + 1):
            for c in range(c_start, c_end + 1):
                for dr, dc in HeuristicEvaluator.DIRECTIONS:
                    seg_end_r = r + 3 * dr
                    seg_end_c = c + 3 * dc
                    if not (0 <= seg_end_r < size and 0 <= seg_end_c < size):
                        continue

                    c0 = grid[r][c]
                    c1 = grid[r + dr][c + dc]
                    c2 = grid[r + 2 * dr][c + 2 * dc]
                    c3 = grid[seg_end_r][seg_end_c]

                    
                    if c1 == player and c2 == player and (
                        (c0 == opp and c3 == empty) or (c0 == empty and c3 == opp)
                    ):
                        if not is_my_turn and opp_captures >= 4:
                            score -= HeuristicEvaluator.WEIGHT_IMMEDIATE_THREAT_WIN
                        else:
                            score -= (
                                HeuristicEvaluator.WEIGHT_EXPOSED_PAIR_BASE
                                + HeuristicEvaluator.WEIGHT_EXPOSED_PAIR_PER_CAP * opp_captures
                            )

                    elif c1 == opp and c2 == opp and (
                        (c0 == player and c3 == empty) or (c0 == empty and c3 == player)
                    ):
                        if is_my_turn and player_captures >= 4:
                            score += HeuristicEvaluator.WEIGHT_IMMEDIATE_THREAT_WIN
                        else:
                            score += (
                                HeuristicEvaluator.WEIGHT_ACTIVE_CAPTURE_BASE
                                + HeuristicEvaluator.WEIGHT_ACTIVE_CAPTURE_PER_CAP * player_captures
                            )

        return score

    @abstractmethod
    def evaluate_board(
        self,
        board: Board,
        player: Stone,
        player_captures: int,
        opponent_captures: int,
    ) -> int:
        """Evaluate the overall board score for the given player (next to move)."""
