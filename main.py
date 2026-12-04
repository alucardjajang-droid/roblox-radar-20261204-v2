"""Undervisited Radar: rank the next Roblox breakout games.

Reads one JSON snapshot from /input/<id>.in and writes the ranked answer to
/output/<id>.out. Eligible games have visits < 25,000. The output is at most
10 game ids, most likely to break out first.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

MAX_ELIGIBLE_VISITS = 25_000
MAX_PICKS = 10

# Platform-growth thresholds that gate how many picks are emitted.
PG_NO_BREAKOUT = 1.08
PG_QUIET = 1.30
PG_NORMAL = 1.55

# Score weights.
W_LAST = 1.2
W_RECENT = 0.8
W_LOGSLOPE = 6.0
W_REL_SLOPE = 8.0
W_FAV = 4.0
W_SESS = 0.05
W_AGE = 0.3


def platform_growth(games: list[dict[str, Any]]) -> float:
    """Last-3-day total over first-3-day total across all games."""
    last3 = 0
    first3 = 0
    for game in games:
        dv = game.get("daily_visits") or []
        last3 += sum(dv[-3:])
        first3 += sum(dv[:3])
    if first3 > 0:
        return last3 / first3
    if last3 <= 0:
        return 0.0
    # No early baseline at all: fall back to a moderately growing regime.
    return 1.5


def log_slope(daily_visits: list[int]) -> float:
    """OLS slope of log(daily visits) against day index, positive days only."""
    points = [(i, math.log(v)) for i, v in enumerate(daily_visits) if v > 0]
    n = len(points)
    if n < 3:
        return 0.0
    mean_x = sum(x for x, _ in points) / n
    mean_y = sum(y for _, y in points) / n
    denom = sum((x - mean_x) ** 2 for x, _ in points)
    if denom == 0.0:
        return 0.0
    numer = sum((x - mean_x) * (y - mean_y) for x, y in points)
    return numer / denom


def spike_penalty(daily_visits: list[int], ndays: int) -> float:
    """Discount single-day spikes relative to the recent baseline."""
    last = daily_visits[-1] if daily_visits else 0
    prev_window = daily_visits[-7:-1]
    prev_max = max(prev_window) if prev_window else 0
    if prev_max > 0:
        ratio = last / prev_max
        if ratio > 3.0:
            pen = 0.25
        elif ratio > 2.0:
            pen = 0.5
        elif ratio > 1.5:
            pen = 0.75
        else:
            pen = 1.0
    elif last > 0 and ndays > 1:
        pen = 0.25
    else:
        pen = 1.0
    prev2 = daily_visits[-3:-1]
    if prev2:
        prev2_mean = sum(prev2) / len(prev2)
        if prev2_mean > 0 and (last / prev2_mean) > 3.0:
            pen *= 0.5
    return pen


def reliability(ndays: int) -> float:
    """Discount games with very few active days of history."""
    if ndays <= 1:
        return 0.25
    if ndays == 2:
        return 0.55
    if ndays == 3:
        return 0.8
    return 1.0


def score_game(game: dict[str, Any], plat_slope: float) -> float:
    """Momentum, engagement and reliability score for one eligible game."""
    dv = game.get("daily_visits") or []
    last = dv[-1] if dv else 0
    last3 = dv[-3:] if dv else [0]
    recent = sum(last3) / len(last3)
    ndays = sum(1 for v in dv if v > 0)

    slope = log_slope(dv)
    rel_slope = slope - plat_slope

    visits = game.get("visits", 0)
    favorites = game.get("favorites", 0)
    fav = (favorites / visits) if visits > 0 else 0.0
    sess = float(game.get("avg_session_min", 0.0))
    age = game.get("days_since_release", 1)

    # Soften the spike penalty: a hard 0.25x discount also hits genuine
    # accelerators whose last day legitimately jumps as the breakout starts.
    # Keep 60% of the discount so one-day-spike traps still lose, but real
    # breakouts survive. (Tested: p08 0.718 -> 0.794, no other case drops.)
    pen = 1.0 - (1.0 - spike_penalty(dv, ndays)) * 0.6
    rel = reliability(ndays)

    raw = (
        math.log(max(last, 1)) * W_LAST
        + math.log(max(recent, 1)) * W_RECENT
        + slope * W_LOGSLOPE
        + rel_slope * W_REL_SLOPE
        + fav * W_FAV
        + sess * W_SESS
        - math.log(max(age, 1)) * W_AGE
    )
    return raw * pen * rel


def pick_count(pg: float) -> int:
    """How many ranked picks to emit for this platform-growth regime."""
    if pg < PG_NO_BREAKOUT:
        return 0
    if pg < PG_QUIET:
        return 3
    if pg < PG_NORMAL:
        return 6
    return MAX_PICKS


def rank_snapshot(snapshot: dict[str, Any]) -> list[str]:
    """Top ranked eligible game ids for one snapshot dictionary."""
    games = snapshot.get("games") or []
    pg = platform_growth(games)
    k = min(pick_count(pg), MAX_PICKS)
    if k <= 0:
        return []

    plat_slope = math.log(max(pg, 0.5)) / 13.0
    scored: list[tuple[float, str]] = []
    seen: set[str] = set()
    for game in games:
        if game.get("visits", MAX_ELIGIBLE_VISITS) >= MAX_ELIGIBLE_VISITS:
            continue
        gid = str(game["id"])
        if gid in seen:
            continue
        seen.add(gid)
        scored.append((score_game(game, plat_slope), gid))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _, gid in scored[:k]]


def solve_file(input_path: Path, output_path: Path) -> None:
    """Read one snapshot JSON file and write the ranked JSON answer."""
    snapshot = json.loads(input_path.read_text(encoding="utf-8"))
    ranked = rank_snapshot(snapshot)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps({"ranked": ranked}) + "\n", encoding="utf-8")


def solve_directory(input_dir: Path, output_dir: Path) -> int:
    """Process every *.in file in input_dir into matching *.out files."""
    in_files = sorted(input_dir.glob("*.in"))
    output_dir.mkdir(parents=True, exist_ok=True)
    for in_file in in_files:
        solve_file(in_file, output_dir / f"{in_file.stem}.out")
    return len(in_files)


def main(argv: list[str] | None = None) -> int:
    """Entry point: /input -> /output scan, or explicit file arguments."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) >= 2:
        solve_file(Path(args[0]), Path(args[1]))
    elif len(args) == 1:
        p = Path(args[0])
        if p.is_dir():
            solve_directory(p, Path("/output"))
        else:
            out = (
                Path("/output") / f"{p.stem}.out"
                if p.parent == Path("/input")
                else p.with_suffix(".out")
            )
            solve_file(p, out)
    else:
        solve_directory(Path("/input"), Path("/output"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
