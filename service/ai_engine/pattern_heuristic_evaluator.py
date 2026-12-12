"""Pattern-table board evaluation heuristic for the AI engine."""

from __future__ import annotations

from model.board_representation.board import Board
from model.board_representation.stone import Stone
from service.ai_engine.heuristic_evaluator import HeuristicEvaluator


class PatternHeuristicEvaluator(HeuristicEvaluator):
    """Scores board positions based on discrete tuple stone patterns and capture counts."""

    # Directions
    dx = [0, 1, 1, 1]
    dy = [1, 1, 0, -1]

    # States Weights
    WEIGHT_TWO_SPACE_STRETCH_PAIR = 12
    WEIGHT_PAIR = 15
    WEIGHT_STRETCH_PAIR = 35
    WEIGHT_CLOSED_STRETCH_TRIA = 50
    WEIGHT_CLOSED_TRIA = 60
    WEIGHT_OPEN_STRETCH_TRIA = 350
    WEIGHT_OPEN_TRIA = 400
    WEIGHT_CLOSED_TESSERA = 1500
    WEIGHT_OPEN_TESSERA = 10000
    WEIGHT_IMMEDIATE_THREAT_WIN = HeuristicEvaluator.WEIGHT_IMMEDIATE_THREAT_WIN
    WEIGHT_COMPLETE_PENTE = HeuristicEvaluator.WEIGHT_COMPLETE_PENTE

    DOUBLE_THREAT_BONUS = 3000

    # State Keys
    # Length 4
    KEY_TWO_SPACE_STRETCH = (1, 0, 0, 1)
    KEY_PAIR = (0, 1, 1, 0)

    # Length 5
    KEY_STRETCH_PAIR = (0, 1, 0, 1, 0)
    KEY_CLOSED_TRIA_OPP_FWD = (2, 1, 1, 1, 0)
    KEY_CLOSED_TRIA_OPP_REV = (0, 1, 1, 1, 2)
    KEY_CLOSED_TRIA_WALL_FWD = (3, 1, 1, 1, 0)
    KEY_CLOSED_TRIA_WALL_REV = (0, 1, 1, 1, 3)
    KEY_OPEN_TRIA = (0, 1, 1, 1, 0)
    KEY_COMPLETE_PENTE = (1, 1, 1, 1, 1)

    # Length 6
    KEY_CLOSED_STRETCH_TRIA_1_OPP_FWD = (2, 1, 1, 0, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_1_OPP_REV = (0, 1, 0, 1, 1, 2)
    KEY_CLOSED_STRETCH_TRIA_1_WALL_FWD = (3, 1, 1, 0, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_1_WALL_REV = (0, 1, 0, 1, 1, 3)
    KEY_CLOSED_STRETCH_TRIA_2_OPP_FWD = (2, 1, 0, 1, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_2_OPP_REV = (0, 1, 1, 0, 1, 2)
    KEY_CLOSED_STRETCH_TRIA_2_WALL_FWD = (3, 1, 0, 1, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_2_WALL_REV = (0, 1, 1, 0, 1, 3)
    KEY_OPEN_STRETCH_TRIA_FWD = (0, 1, 1, 0, 1, 0)
    KEY_OPEN_STRETCH_TRIA_REV = (0, 1, 0, 1, 1, 0)
    KEY_CLOSED_TESSERA_OPP_FWD = (2, 1, 1, 1, 1, 0)
    KEY_CLOSED_TESSERA_OPP_REV = (0, 1, 1, 1, 1, 2)
    KEY_CLOSED_TESSERA_WALL_FWD = (3, 1, 1, 1, 1, 0)
    KEY_CLOSED_TESSERA_WALL_REV = (0, 1, 1, 1, 1, 3)
    KEY_OPEN_TESSERA = (0, 1, 1, 1, 1, 0)

    # State Tables
    STATE_TABLE_4 = {
        KEY_TWO_SPACE_STRETCH: (WEIGHT_TWO_SPACE_STRETCH_PAIR, False),
        KEY_PAIR: (WEIGHT_PAIR, False),
    }

    STATE_TABLE_5 = {
        KEY_STRETCH_PAIR: (WEIGHT_STRETCH_PAIR, False),
        KEY_CLOSED_TRIA_OPP_FWD: (WEIGHT_CLOSED_TRIA, False),
        KEY_CLOSED_TRIA_OPP_REV: (WEIGHT_CLOSED_TRIA, False),
        KEY_CLOSED_TRIA_WALL_FWD: (WEIGHT_CLOSED_TRIA, False),
        KEY_CLOSED_TRIA_WALL_REV: (WEIGHT_CLOSED_TRIA, False),
        KEY_OPEN_TRIA: (WEIGHT_OPEN_TRIA, True),
        KEY_COMPLETE_PENTE: (WEIGHT_COMPLETE_PENTE, True),
    }

    STATE_TABLE_6 = {
        KEY_CLOSED_STRETCH_TRIA_1_OPP_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_1_OPP_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_1_WALL_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_1_WALL_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_OPP_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_OPP_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_WALL_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_WALL_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_OPEN_STRETCH_TRIA_FWD: (WEIGHT_OPEN_STRETCH_TRIA, True),
        KEY_OPEN_STRETCH_TRIA_REV: (WEIGHT_OPEN_STRETCH_TRIA, True),
        KEY_CLOSED_TESSERA_OPP_FWD: (WEIGHT_CLOSED_TESSERA, True),
        KEY_CLOSED_TESSERA_OPP_REV: (WEIGHT_CLOSED_TESSERA, True),
        KEY_CLOSED_TESSERA_WALL_FWD: (WEIGHT_CLOSED_TESSERA, True),
        KEY_CLOSED_TESSERA_WALL_REV: (WEIGHT_CLOSED_TESSERA, True),
        KEY_OPEN_TESSERA: (WEIGHT_OPEN_TESSERA, True),
    }

    STATE_TABLES = [
        (6, STATE_TABLE_6),
        (5, STATE_TABLE_5),
        (4, STATE_TABLE_4),
    ]

    _TESSERA_KEYS = frozenset({
        KEY_CLOSED_TESSERA_OPP_FWD,
        KEY_CLOSED_TESSERA_OPP_REV,
        KEY_CLOSED_TESSERA_WALL_FWD,
        KEY_CLOSED_TESSERA_WALL_REV,
        KEY_OPEN_TESSERA,
    })

    def evaluate_board(
        self,
        board: Board,
        player: Stone,
        player_captures: int,
        opponent_captures: int,
    ) -> int:
        """Evaluate the overall board score for the given player (next to move)."""
        opponent = Stone.BLACK if player is Stone.WHITE else Stone.WHITE
        bbox = self._compute_bounding_box(board)
        player_score = (
            self.evaluate_patterns(board, player, is_my_turn=True, bbox=bbox)
            + self.evaluate_captures(
                board,
                player,
                is_my_turn=True,
                player_captures=player_captures,
                opp_captures=opponent_captures,
                bbox=bbox,
            )
        )
        opponent_score = (
            self.evaluate_patterns(board, opponent, is_my_turn=False, bbox=bbox)
            + self.evaluate_captures(
                board,
                opponent,
                is_my_turn=False,
                player_captures=opponent_captures,
                opp_captures=player_captures,
                bbox=bbox,
            )
        )
        return player_score - opponent_score

    @staticmethod
    def evaluate_patterns(
        board: Board,
        player: Stone,
        is_my_turn: bool = False,
        bbox: tuple[int, int, int, int] | None = None,
    ) -> int:
        """Evaluate stone patterns for player, accounting for turn tempo."""
        if bbox is None:
            bbox = HeuristicEvaluator._compute_bounding_box(board)
        if bbox is None:
            return 0

        min_r, max_r, min_c, max_c = bbox
        score, forcing_threats = 0, 0
        board_length, board_grid = board._size, board._grid
        r_start = max(-1, min_r - 2)
        r_end = min(board_length - 1, max_r + 2)
        c_start = max(-1, min_c - 2)
        c_end = min(board_length, max_c + 2)

        for i in range(r_start, r_end + 1):
            for j in range(c_start, c_end + 1):
                for k in range(4):
                    dx_k = PatternHeuristicEvaluator.dx[k]
                    dy_k = PatternHeuristicEvaluator.dy[k]
                    window = []
                    curr_i, curr_j = i, j
                    for _ in range(6):
                        if curr_i < 0 or curr_j < 0 or curr_i >= board_length or curr_j >= board_length:
                            curr_stone = 3
                        elif board_grid[curr_i][curr_j] == Stone.EMPTY:
                            curr_stone = 0
                        elif board_grid[curr_i][curr_j] == player:
                            curr_stone = 1
                        else:
                            curr_stone = 2
                        window.append(curr_stone)
                        curr_i += dx_k
                        curr_j += dy_k

                    window_tuple = tuple(window)

                    for length, table in PatternHeuristicEvaluator.STATE_TABLES:
                        key = window_tuple[:length]
                        result = table.get(key)
                        if result is not None:
                            weight, is_forcing = result
                            if is_my_turn and length == 6 and key in PatternHeuristicEvaluator._TESSERA_KEYS:
                                weight = PatternHeuristicEvaluator.WEIGHT_IMMEDIATE_THREAT_WIN
                            score += weight
                            if is_forcing:
                                forcing_threats += 1
                            break
        if forcing_threats > 1:
            score += PatternHeuristicEvaluator.DOUBLE_THREAT_BONUS
        return score
