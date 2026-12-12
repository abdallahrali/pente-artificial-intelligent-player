"""Candidate move generator for the AI engine (6 ordered buckets, no scores)."""

from __future__ import annotations

from typing import List

from model.board_representation.board import Board
from model.board_representation.move import Move
from model.board_representation.stone import Stone
from service.game_rules.pente_rules import PenteRules

MAX_DISTANCE = 2  

BUCKET_ORDER = (
    "win",            
    "block_win",      
    "capture",        
    "block_capture",  
    "near",           
    "far",            
)

class MoveGenerator:
    """Generates candidate moves from a board state, ordered tactically."""

    @staticmethod
    def generate_ai_moves(
        board: Board,
        player: Stone,
        player_captures: int = 0,
        opponent_captures: int = 0,
    ) -> List[Move]:
        """Return empty cells within MAX_DISTANCE of any stone, best-first."""
        if board is None:
            return []

        size = board._size
        center = size // 2

        def center_distance(r: int, c: int) -> int:
            return abs(r - center) + abs(c - center)

        if PenteRules._is_board_empty(board):
            return [Move(center, center)]

        candidates = []
        for r in range(size):
            for c in range(size):
                if board.is_empty(r, c):
                    dist = MoveGenerator._distance_to_nearest_stone(board, size, r, c)
                    if dist is not None:
                        candidates.append((r, c, dist))

        if player is None or player == Stone.EMPTY:
            candidates.sort(key=lambda m: (m[2], center_distance(m[0], m[1])))
            return [Move(r, c) for r, c, _ in candidates]

        opponent = Stone.BLACK if player == Stone.WHITE else Stone.WHITE
        
        buckets = {name: [] for name in BUCKET_ORDER}
        for r, c, dist in candidates:
            name, pairs = MoveGenerator._classify(
                board, r, c, dist, player, opponent, player_captures, opponent_captures
            )
            buckets[name].append((pairs, r, c))
    
        ordered: List[Move] = []
        for name in BUCKET_ORDER:
            buckets[name].sort(key=lambda e: (-e[0], center_distance(e[1], e[2])))
            ordered.extend(Move(r, c) for _, r, c in buckets[name])
        return ordered


    @staticmethod
    def _classify(board, row, col, dist, player, opponent, player_captures, opponent_captures):
        """Return (bucket_name, captured_pairs) for a candidate move."""
        move = Move(row, col)
        win_pairs = PenteRules._WIN_CAPTURE_PAIRS

        my_pairs = MoveGenerator._count_captures(board, row, col, player, opponent)
        opp_pairs = MoveGenerator._count_captures(board, row, col, opponent, player)
        
        if (
            PenteRules.check_five_in_row(board, player, move)
            or (my_pairs and player_captures + my_pairs >= win_pairs)
        ):
            return "win", my_pairs

        if (
            PenteRules.check_five_in_row(board, opponent, move)
            or (opp_pairs and opponent_captures + opp_pairs >= win_pairs)
        ):
            return "block_win", opp_pairs
        
        if my_pairs:
            return "capture", my_pairs
        if opp_pairs:
            return "block_capture", opp_pairs
        return ("near" if dist == 1 else "far"), 0

    @staticmethod
    def _distance_to_nearest_stone(board, size: int, row: int, col: int):
        """Chebyshev distance (1..MAX_DISTANCE) to the closest stone, or None if none is near."""
        best = None
        for r in range(max(0, row - MAX_DISTANCE), min(size, row + MAX_DISTANCE + 1)):
            for c in range(max(0, col - MAX_DISTANCE), min(size, col + MAX_DISTANCE + 1)):
                if not board.is_empty(r, c):
                    d = max(abs(r - row), abs(c - col))
                    if best is None or d < best:
                        best = d
        return best

    @staticmethod
    def _count_captures(board, row: int, col: int, color: Stone, enemy: Stone) -> int:
        """Number of enemy pairs would capture by playing at (row, col)."""
        pairs = 0
        for dr, dc in PenteRules._CAPTURE_DIRECTIONS:
            end_r, end_c = row + 3 * dr, col + 3 * dc
            if not board.in_bounds(end_r, end_c):
                continue
            if (
                board.get_stone(row + dr, col + dc) == enemy
                and board.get_stone(row + 2 * dr, col + 2 * dc) == enemy
                and board.get_stone(end_r, end_c) == color
            ):
                pairs += 1
        return pairs