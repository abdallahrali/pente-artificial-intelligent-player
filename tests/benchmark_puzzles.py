"""Benchmark runner for comparing Pente AI heuristics on cached puzzle samples.

Runs two experiment suites across all heuristics registered in `HEURISTICS`:
1. Depth sweep: depths [1, 2, 3, 5, 10, 30] with a high time limit.
2. Time-limit sweep: time limits [1, 2, 3, 5, 10, 30] seconds at depth 30.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from model.board_representation.board import Board
from model.board_representation.stone import Stone
from service.ai_engine.minimax_ai import MinimaxAI
from service.ai_engine.pattern_heuristic_evaluator import PatternHeuristicEvaluator
from service.ai_engine.potential_heuristic_evaluator import PotentialHeuristicEvaluator

PUZZLE_DIR = PROJECT_ROOT / "test_puzzles"
DEPTHS = [1, 2, 3, 5, 10, 30]
TIME_LIMITS = [1, 2, 3, 5, 10, 30]
HIGH_TIME_LIMIT = 300
DEEP_SEARCH_DEPTH = 30

# Register heuristics to compare here. Any class/object providing
# `evaluate_board(board, player, my_captures, opp_captures) -> float` is supported.
HEURISTICS: dict[str, Any] = {
    "PatternHeuristicEvaluator": PatternHeuristicEvaluator(),
    "PotentialHeuristicEvaluator": PotentialHeuristicEvaluator(),
}


@dataclass(frozen=True)
class PuzzleCase:
    """Single cleaned puzzle loaded from `test_puzzles/`."""

    win_ply: int
    player_to_move: Stone
    my_captures: int
    opp_captures: int
    board: Board
    expected_move: tuple[int, int]


@dataclass(frozen=True)
class BenchmarkConfig:
    """Configuration for a single benchmark sweep point."""

    heuristic_name: str
    evaluator: Any
    experiment: str
    search_depth: int
    time_limit: int


@dataclass(frozen=True)
class PuzzleResult:
    """Outcome of running one AI configuration on one puzzle."""

    correct: bool
    elapsed_sec: float
    nodes: int
    win_ply: int


@dataclass(frozen=True)
class BenchmarkSummary:
    """Aggregated metrics across all puzzles for one `BenchmarkConfig`."""

    total: int
    solved: int
    avg_time_sec: float
    total_time_sec: float
    avg_nodes: float
    by_win_ply: dict[int, tuple[int, int]]

    @property
    def accuracy_pct(self) -> float:
        return (100.0 * self.solved / self.total) if self.total else 0.0


def load_puzzles(puzzle_dir: Path = PUZZLE_DIR) -> list[PuzzleCase]:
    """Load all cleaned `puzzle_*.json` files from `puzzle_dir`."""
    files = sorted(puzzle_dir.glob("puzzle_*.json"))
    if not files:
        raise FileNotFoundError(
            f"No puzzle_*.json files found in {puzzle_dir}. Run `python3 tests/fetch_puzzles.py` first."
        )

    cases: list[PuzzleCase] = []
    for path in files:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        player = Stone(data["playerToMove"])
        captures = data["captures"]
        if player == Stone.WHITE:
            my_caps, opp_caps = captures["p1"], captures["p2"]
        else:
            my_caps, opp_caps = captures["p2"], captures["p1"]

        grid = [[Stone(cell) for cell in row] for row in data["board"]]
        first_move = data["solution"][0]

        cases.append(
            PuzzleCase(
                win_ply=int(data["winPly"]),
                player_to_move=player,
                my_captures=my_caps,
                opp_captures=opp_caps,
                board=Board(size=len(grid), grid=grid),
                expected_move=(int(first_move["row"]), int(first_move["col"])),
            )
        )

    return cases


def evaluate_puzzle(case: PuzzleCase, ai: MinimaxAI) -> PuzzleResult:
    """Run `ai` on a single `PuzzleCase` and check if it picks `expected_move`."""
    start = time.perf_counter()
    move = ai.find_best_move(
        case.board.copy(),
        case.player_to_move,
        case.my_captures,
        case.opp_captures,
    )
    elapsed = time.perf_counter() - start

    picked = (move.get_row(), move.get_col()) if move is not None else None
    return PuzzleResult(
        correct=(picked == case.expected_move),
        elapsed_sec=elapsed,
        nodes=getattr(ai, "_nodes", 0),
        win_ply=case.win_ply,
    )


def summarize_results(results: list[PuzzleResult]) -> BenchmarkSummary:
    """Aggregate individual puzzle outcomes into summary metrics."""
    total = len(results)
    solved = sum(1 for r in results if r.correct)
    total_time = sum(r.elapsed_sec for r in results)
    total_nodes = sum(r.nodes for r in results)

    ply_counts: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for r in results:
        ply_counts[r.win_ply][1] += 1
        if r.correct:
            ply_counts[r.win_ply][0] += 1

    by_win_ply = {ply: (counts[0], counts[1]) for ply, counts in sorted(ply_counts.items())}
    return BenchmarkSummary(
        total=total,
        solved=solved,
        avg_time_sec=(total_time / total) if total else 0.0,
        total_time_sec=total_time,
        avg_nodes=(total_nodes / total) if total else 0.0,
        by_win_ply=by_win_ply,
    )


def run_benchmark(config: BenchmarkConfig, cases: list[PuzzleCase]) -> BenchmarkSummary:
    """Execute one benchmark configuration across all puzzle cases."""
    ai = MinimaxAI(
        time_limit=config.time_limit,
        search_depth=config.search_depth,
        evaluator=config.evaluator,
    )
    results = [evaluate_puzzle(case, ai) for case in cases]
    return summarize_results(results)


def build_experiments(
    heuristics: dict[str, Any] = HEURISTICS,
) -> tuple[list[BenchmarkConfig], list[BenchmarkConfig]]:
    """Build the depth-sweep and time-limit-sweep configuration lists."""
    depth_configs: list[BenchmarkConfig] = []
    time_configs: list[BenchmarkConfig] = []

    for name, evaluator in heuristics.items():
        for depth in DEPTHS:
            depth_configs.append(
                BenchmarkConfig(
                    heuristic_name=name,
                    evaluator=evaluator,
                    experiment="depth_sweep",
                    search_depth=depth,
                    time_limit=HIGH_TIME_LIMIT,
                )
            )
        for limit in TIME_LIMITS:
            time_configs.append(
                BenchmarkConfig(
                    heuristic_name=name,
                    evaluator=evaluator,
                    experiment="time_sweep",
                    search_depth=DEEP_SEARCH_DEPTH,
                    time_limit=limit,
                )
            )

    return depth_configs, time_configs


def print_results_table(title: str, rows: list[tuple[BenchmarkConfig, BenchmarkSummary]]) -> None:
    """Print a formatted console table for a benchmark suite."""
    print(f"\n=== {title} ===")
    header = (
        f"{'Heuristic':<36} {'Depth':>5} {'TimeLim':>7} "
        f"{'Solved':>8} {'Acc %':>7} {'Avg(s)':>8} {'Tot(s)':>9} {'AvgNodes':>10}  By winPly"
    )
    print(header)
    print("-" * len(header))

    for cfg, summary in rows:
        ply_str = " ".join(
            f"p{ply}:{ok}/{tot}" for ply, (ok, tot) in summary.by_win_ply.items()
        )
        print(
            f"{cfg.heuristic_name:<36} {cfg.search_depth:>5} {cfg.time_limit:>6}s "
            f"{summary.solved:>3}/{summary.total:<4} {summary.accuracy_pct:>6.1f}% "
            f"{summary.avg_time_sec:>8.3f} {summary.total_time_sec:>9.2f} "
            f"{summary.avg_nodes:>10.0f}  {ply_str}"
        )


def main() -> None:
    """Load cached puzzles and run both benchmark suites."""
    cases = load_puzzles()
    print(f"Loaded {len(cases)} puzzles from {PUZZLE_DIR}")
    print(f"Registered heuristics: {', '.join(HEURISTICS.keys())}")

    depth_configs, time_configs = build_experiments()

    depth_rows: list[tuple[BenchmarkConfig, BenchmarkSummary]] = []
    for cfg in depth_configs:
        print(
            f"Running depth sweep: {cfg.heuristic_name} "
            f"(depth={cfg.search_depth}, time_limit={cfg.time_limit}s)...",
            flush=True,
        )
        depth_rows.append((cfg, run_benchmark(cfg, cases)))
    print_results_table(f"Depth Sweep (time_limit={HIGH_TIME_LIMIT}s)", depth_rows)

    time_rows: list[tuple[BenchmarkConfig, BenchmarkSummary]] = []
    for cfg in time_configs:
        print(
            f"Running time sweep:  {cfg.heuristic_name} "
            f"(depth={cfg.search_depth}, time_limit={cfg.time_limit}s)...",
            flush=True,
        )
        time_rows.append((cfg, run_benchmark(cfg, cases)))
    print_results_table(f"Time-Limit Sweep (depth={DEEP_SEARCH_DEPTH})", time_rows)


if __name__ == "__main__":
    main()
