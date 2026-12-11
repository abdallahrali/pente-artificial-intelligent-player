"""Deterministic Pente puzzle fetcher for local AI benchmarking.

Fetches a fixed set of 72 daily Pente puzzles from playabstractgames.com
by walking backwards via `prevDay` from 2026-12-11 to 2026-10-01 and stores
them locally under `test_puzzles/` (gitignored).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_BASE_URL = "https://playabstractgames.com/api/puzzles/daily"
DEFAULT_START_DAY = "2026-12-11"
DEFAULT_TODAY = "2026-12-11"
DEFAULT_COUNT = 72
DEFAULT_OUTPUT_DIR = Path("test_puzzles")


def fetch_daily_puzzle(day: str, today: str = DEFAULT_TODAY, timeout: int = 15) -> dict[str, Any]:
    """Fetch a single daily Pente puzzle payload for the given YYYY-MM-DD day."""
    query = urllib.parse.urlencode({"gameSlug": "pente", "day": day, "today": today})
    url = f"{API_BASE_URL}?{query}"
    req = urllib.request.Request(url, headers={"User-Agent": "PenteAI-Benchmark/1.0"})

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            time.sleep(0.5 * (attempt + 1))

    raise RuntimeError(f"Failed to fetch puzzle for day={day}: {last_error}") from last_error


def fetch_puzzle_samples(
    count: int = DEFAULT_COUNT,
    start_day: str = DEFAULT_START_DAY,
    today: str = DEFAULT_TODAY,
) -> list[dict[str, Any]]:
    """Deterministically collect `count` puzzles walking backwards via `prevDay`."""
    samples: list[dict[str, Any]] = []
    seen_days: set[str] = set()
    current_day: str | None = start_day

    while len(samples) < count and current_day:
        if current_day in seen_days:
            break
        seen_days.add(current_day)

        payload = fetch_daily_puzzle(current_day, today=today)
        puzzle = payload.get("puzzle")
        if puzzle is not None:
            samples.append(
                {
                    "day": payload.get("day", current_day),
                    "puzzle": puzzle,
                }
            )
            print(
                f"[{len(samples):3d}/{count}] Fetched {payload.get('day', current_day)} "
                f"({puzzle.get('shortId', '?')}, winPly={puzzle.get('winPly', '?')})"
            )

        current_day = payload.get("prevDay")

    return samples


def format_puzzle_filename(day: str) -> str:
    """Convert YYYY-MM-DD into `puzzle_DD-MM-YYYY.json`."""
    yyyy, mm, dd = day.split("-")
    return f"puzzle_{dd}-{mm}-{yyyy}.json"


def clean_puzzle(day: str, puzzle: dict[str, Any]) -> dict[str, Any]:
    """Strip unused API metadata and keep only board state, turn, captures, and solution."""
    inner_state = puzzle["state"]["state"]
    return {
        "day": day,
        "shortId": puzzle.get("shortId"),
        "difficultyTier": puzzle.get("difficultyTier"),
        "winPly": puzzle.get("winPly"),
        "winType": puzzle.get("winType"),
        "playerToMove": inner_state["playerToMove"],
        "captures": inner_state["captures"],
        "board": inner_state["board"],
        "solution": puzzle["solution"],
    }


def save_puzzles(samples: list[dict[str, Any]], output_dir: Path) -> None:
    """Write each cleaned puzzle sample to its own JSON file in `output_dir`."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for sample in samples:
        payload = clean_puzzle(sample["day"], sample["puzzle"])
        file_path = output_dir / format_puzzle_filename(sample["day"])
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)


def main() -> None:
    """Fetch, clean, and save the 72 Pente puzzle samples."""
    existing_files = list(DEFAULT_OUTPUT_DIR.glob("puzzle_*.json")) if DEFAULT_OUTPUT_DIR.exists() else []
    if len(existing_files) >= DEFAULT_COUNT:
        print(f"Already have {len(existing_files)} cached puzzle files in {DEFAULT_OUTPUT_DIR}.")
        return

    samples = fetch_puzzle_samples(
        count=DEFAULT_COUNT,
        start_day=DEFAULT_START_DAY,
        today=DEFAULT_TODAY,
    )
    if len(samples) < DEFAULT_COUNT:
        raise RuntimeError(f"Expected {DEFAULT_COUNT} puzzles, but only fetched {len(samples)}.")

    save_puzzles(samples, DEFAULT_OUTPUT_DIR)
    print(f"Saved {len(samples)} puzzle files to {DEFAULT_OUTPUT_DIR}")


if __name__ == "__main__":
    main()
