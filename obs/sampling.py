"""Budgeted sampling: errors always pass, routine lines are sampled when over budget."""
from __future__ import annotations

KEEP_LEVELS = {"error", "fatal", "critical"}


class Sampler:
    def __init__(self, budget_per_sec: int):
        self.budget, self.second, self.count = budget_per_sec, None, 0

    def keep(self, level: str, ts: int, n_seen_in_second: int | None = None) -> bool:
        if level.lower() in KEEP_LEVELS:
            return True
        if self.second != ts:
            self.second, self.count = ts, 0
        self.count += 1
        if self.count <= self.budget:
            return True
        # over budget: keep roughly 1 in 10 of the excess so the shape of the traffic survives
        return (self.count - self.budget) % 10 == 0
