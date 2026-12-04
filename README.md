# Undervisited Radar — Next Roblox Breakout

[![Bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/alucardjajang-droid/roblox-radar-20261204-v2/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/alucardjajang-droid/roblox-radar-20261204-v2/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Ranks eligible undervisited Roblox games (`visits < 25,000`) by breakout potential from a daily snapshot JSON (`/input/<id>.in` -> `/output/<id>.out`, or `python3 main.py <input.in> <output.out>`).

## Ranking Approach

Each eligible game is scored using its latest daily visits, 3-day recent average, log-linear daily visit acceleration both in absolute terms and relative to the platform-wide trend, favorites-to-visits ratio, average session duration, and a log-age discount. Single-day visit spikes and brand-new games with 1–3 active days are heavily penalized to avoid transient traps. Finally, aggregate platform growth (`last-3-day / first-3-day` totals across all games) gates how many picks are emitted (0, 3, 6, or 10), returning an empty list during flat no-breakout weeks.
