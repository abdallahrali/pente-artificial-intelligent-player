"""Fast head-to-head benchmark comparing Minimax with and without Alpha-Beta pruning."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from model.board_representation.board import Board
from model.board_representation.stone import Stone
from service.ai_engine.minimax_ai import MinimaxAI
from service.ai_engine.pattern_heuristic_evaluator import PatternHeuristicEvaluator
from service.ai_engine.potential_heuristic_evaluator import PotentialHeuristicEvaluator

PUZZLE_DIR = PROJECT_ROOT / "test_puzzles"
SAMPLES_PER_PLY = 5
DEPTHS = [1, 2]


def load_balanced_sample() -> list[tuple[str, int, Board, Stone, int, int]]:
    by_ply: dict[int, list] = {3: [], 5: [], 7: []}
    for path in sorted(PUZZLE_DIR.glob("puzzle_*.json")):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        ply = int(data["winPly"])
        if ply in by_ply and len(by_ply[ply]) < SAMPLES_PER_PLY:
            player = Stone(data["playerToMove"])
            caps = data["captures"]
            my_caps, opp_caps = (caps["p1"], caps["p2"]) if player == Stone.WHITE else (caps["p2"], caps["p1"])
            grid = [[Stone(cell) for cell in row] for row in data["board"]]
            by_ply[ply].append((path.stem, ply, Board(size=len(grid), grid=grid), player, my_caps, opp_caps))
    return by_ply[3] + by_ply[5] + by_ply[7]


def run_ab_comparison() -> None:
    cases = load_balanced_sample()
    evaluators = [
        ("PatternHeuristicEvaluator", PatternHeuristicEvaluator()),
        ("PotentialHeuristicEvaluator", PotentialHeuristicEvaluator()),
    ]

    print(f"Running Alpha-Beta ON vs OFF on {len(cases)} balanced puzzles (root move only)...\n")
    header = (
        f"{'Heuristic':<28} {'Depth':>5} | "
        f"{'Nodes(OFF)':>10} {'Nodes(ON)':>10} {'Pruned%':>8} | "
        f"{'Time(OFF)':>9} {'Time(ON)':>9} {'Speedup':>8} | {'ExactMatch':>10}"
    )
    print(header)
    print("-" * len(header))

    for name, evaluator in evaluators:
        for depth in DEPTHS:
            ai_off = MinimaxAI(evaluator=evaluator, use_alpha_beta_pruning=False, time_limit=300.0, search_depth=depth)
            ai_on = MinimaxAI(evaluator=evaluator, use_alpha_beta_pruning=True, time_limit=300.0, search_depth=depth)

            nodes_off_tot, nodes_on_tot = 0, 0
            time_off_tot, time_on_tot = 0.0, 0.0
            matches = 0

            for _, _, board, player, my_caps, opp_caps in cases:
                t0 = time.perf_counter()
                move_off = ai_off.find_best_move(board.copy(), player, my_caps, opp_caps)
                time_off_tot += time.perf_counter() - t0
                nodes_off_tot += ai_off._nodes

                t0 = time.perf_counter()
                move_on = ai_on.find_best_move(board.copy(), player, my_caps, opp_caps)
                time_on_tot += time.perf_counter() - t0
                nodes_on_tot += ai_on._nodes

                if move_off == move_on:
                    matches += 1

            avg_n_off = nodes_off_tot / len(cases)
            avg_n_on = nodes_on_tot / len(cases)
            pruned_pct = 100.0 * (1.0 - (avg_n_on / avg_n_off)) if avg_n_off else 0.0
            avg_t_off = time_off_tot / len(cases)
            avg_t_on = time_on_tot / len(cases)
            speedup = (avg_t_off / avg_t_on) if avg_t_on > 0 else 0.0

            print(
                f"{name:<28} {depth:>5} | "
                f"{avg_n_off:>10.0f} {avg_n_on:>10.0f} {pruned_pct:>7.1f}% | "
                f"{avg_t_off:>8.3f}s {avg_t_on:>8.3f}s {speedup:>7.1f}x | "
                f"{matches:>6}/{len(cases)}"
            )


if __name__ == "__main__":
    run_ab_comparison()