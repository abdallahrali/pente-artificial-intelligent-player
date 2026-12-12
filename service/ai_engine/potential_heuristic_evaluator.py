"""Continuous, feature-based linear board evaluator for the Pente AI engine."""

from __future__ import annotations

from model.board_representation.board import Board
from model.board_representation.stone import Stone
from service.ai_engine.heuristic_evaluator import HeuristicEvaluator


class PotentialHeuristicEvaluator(HeuristicEvaluator):
    """Evaluates board positions using live 5-window potential, pivot forks, connectivity, and capture balance."""

    DIRECTIONS: tuple[tuple[int, int], ...] = HeuristicEvaluator.DIRECTIONS

    # Sliding 5-cell live window weights feature
    WEIGHT_WINDOW_1 = 2
    WEIGHT_WINDOW_2 = 15
    WEIGHT_WINDOW_3 = 120
    WEIGHT_WINDOW_4 = 2000
    WEIGHT_IMMEDIATE_THREAT_WIN = HeuristicEvaluator.WEIGHT_IMMEDIATE_THREAT_WIN
    WEIGHT_COMPLETE_PENTE = HeuristicEvaluator.WEIGHT_COMPLETE_PENTE

    # Multi-axis intersection / fork synergy feature
    WEIGHT_PIVOT_FORK = 1500

    # Stone connectivity & cluster cohesion feature
    WEIGHT_ORTHO_NEIGHBOR = 4
    WEIGHT_DIAG_NEIGHBOR = 6

    def evaluate_board(
        self,
        board: Board,
        player: Stone,
        player_captures: int,
        opponent_captures: int,
    ) -> int:
        """Evaluate the board for `player` (player next to move) minus `opponent`."""
        opponent = Stone.BLACK if player is Stone.WHITE else Stone.WHITE
        bbox = self._compute_bounding_box(board)
        player_score = self._evaluate_player(
            board=board,
            bbox=bbox,
            player=player,
            opp=opponent,
            is_my_turn=True,
            player_captures=player_captures,
            opp_captures=opponent_captures,
        )
        opponent_score = self._evaluate_player(
            board=board,
            bbox=bbox,
            player=opponent,
            opp=player,
            is_my_turn=False,
            player_captures=opponent_captures,
            opp_captures=player_captures,
        )
        return player_score - opponent_score

    @staticmethod
    def _evaluate_player(
        board: Board,
        bbox: tuple[int, int, int, int] | None,
        player: Stone,
        opp: Stone,
        is_my_turn: bool,
        player_captures: int,
        opp_captures: int,
    ) -> int:
        """Compute the total feature score for `player`."""
        score = HeuristicEvaluator.evaluate_captures(
            board=board,
            player=player,
            is_my_turn=is_my_turn,
            player_captures=player_captures,
            opp_captures=opp_captures,
            bbox=bbox,
        )
        if bbox is None:
            return score

        size = board._size
        grid = board._grid
        min_r, max_r, min_c, max_c = bbox

        r_start = max(0, min_r - 4)
        r_end = min(size - 1, max_r + 4)
        c_start = max(0, min_c - 4)
        c_end = min(size - 1, max_c + 4)

        # Feature A & B: Sliding 5-cell live windows and multi-axis pivot intersections
        threat_axes: dict[tuple[int, int], int] = {}
        empty = Stone.EMPTY

        for r in range(r_start, r_end + 1):
            for c in range(c_start, c_end + 1):
                for axis_idx, (dr, dc) in enumerate(PotentialHeuristicEvaluator.DIRECTIONS):
                    end_r = r + 4 * dr
                    end_c = c + 4 * dc
                    if 0 <= end_r < size and 0 <= end_c < size:
                        stone_count = 0
                        blocked = False
                        empty_cells: list[tuple[int, int]] = []

                        for step in range(5):
                            nr = r + step * dr
                            nc = c + step * dc
                            cell = grid[nr][nc]
                            if cell == opp:
                                blocked = True
                                break
                            if cell == player:
                                stone_count += 1
                            else:
                                empty_cells.append((nr, nc))

                        if not blocked and stone_count > 0:
                            if stone_count == 1:
                                score += PotentialHeuristicEvaluator.WEIGHT_WINDOW_1
                            elif stone_count == 2:
                                score += PotentialHeuristicEvaluator.WEIGHT_WINDOW_2
                            elif stone_count == 3:
                                score += PotentialHeuristicEvaluator.WEIGHT_WINDOW_3
                            elif stone_count == 4:
                                if is_my_turn:
                                    prev_r = r - dr
                                    prev_c = c - dc
                                    is_second_half_of_open_tessera = (
                                        0 <= prev_r < size
                                        and 0 <= prev_c < size
                                        and grid[prev_r][prev_c] == empty
                                        and empty_cells[0] == (end_r, end_c)
                                    )
                                    if not is_second_half_of_open_tessera:
                                        score += PotentialHeuristicEvaluator.WEIGHT_IMMEDIATE_THREAT_WIN
                                else:
                                    score += PotentialHeuristicEvaluator.WEIGHT_WINDOW_4
                            elif stone_count == 5:
                                score += PotentialHeuristicEvaluator.WEIGHT_COMPLETE_PENTE

                            if stone_count >= 3:
                                axis_bit = 1 << axis_idx
                                for pos in empty_cells:
                                    threat_axes[pos] = threat_axes.get(pos, 0) | axis_bit

        # Feature B: Award pivot fork bonus for empty cells touched by >= 2 distinct axes
        for axis_mask in threat_axes.values():
            if axis_mask & (axis_mask - 1):
                score += PotentialHeuristicEvaluator.WEIGHT_PIVOT_FORK

        # Feature D: Stone connectivity & cluster cohesion
        for r in range(min_r, max_r + 1):
            row = grid[r]
            for c in range(min_c, max_c + 1):
                if row[c] != player:
                    continue
                for dr in (-1, 0, 1):
                    nr = r + dr
                    if not (0 <= nr < size):
                        continue
                    nrow = grid[nr]
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nc = c + dc
                        if 0 <= nc < size and nrow[nc] == player:
                            if dr == 0 or dc == 0:
                                score += PotentialHeuristicEvaluator.WEIGHT_ORTHO_NEIGHBOR
                            else:
                                score += PotentialHeuristicEvaluator.WEIGHT_DIAG_NEIGHBOR

        return score
