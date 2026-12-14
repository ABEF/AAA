"""Offline ordinary V12 adjustment clock for paired historical comparisons.

The caller supplies sampled, corroborated sides and a separate guarded decision.
Observations/clears settle immediately in this model. No claims about continuous
prices, inclusion, gas, keeper receipts, operator exceptions or outage recovery.
"""
from random import Random
from typing import Callable


CHECK = 240
DURATION = 600
MAX_GAP = 300
RETRY = 3600


class Timing:
    """One stable policy and one bucket, initially replaced at `start`."""

    def __init__(self, start: int, seed: str, interval: int = 43200):
        if type(start) is not int or start < 0 or type(interval) is not int or not 600 <= interval <= 604800:
            raise ValueError("Invalid clock or rebalance interval")
        if not isinstance(seed, str) or not seed:
            raise ValueError("Supply the same nonempty path seed to all comparison arms")
        self.seed = seed
        self.interval = interval
        self.last_adjustment = start
        self._eligible = start + interval
        self._prior_delay = None
        self._attempt = 0
        self._counts = dict(checks=0, samples=0, resets=0, draws=0, accepted=0, rejected=0)
        self._clear()
        self.next_at = self._next(start)

    def summary(self) -> dict[str, int]:
        return self._counts.copy()

    def _clear(self):
        self._side = 0
        self._first = self._last = self._execution = None

    def _draw(self) -> int:
        # Pair the same adjustment and attempt across arms independently of
        # their timestamps. Never repeat the preceding delay, even on a reset.
        rng = Random(f"V12/{self.seed}/{self._counts['accepted']}/{self._attempt}")
        draw = rng.randrange(60, 301)
        if draw == self._prior_delay:
            other = rng.randrange(60, 300)
            draw = other + int(other >= draw)
        self._prior_delay = draw
        self._attempt += 1
        self._counts["draws"] += 1
        return draw

    def _next(self, now: int) -> int:
        deadlines = [now + CHECK, self._eligible - DURATION - MAX_GAP, self._eligible]
        if self._first is not None:
            deadlines.append(self._first + DURATION)
        if self._execution is not None:
            deadlines.append(self._execution)
        return min(stamp for stamp in deadlines if stamp > now)

    def step(self, side: int, execute: Callable[[], bool], *, at: int | None = None) -> str:
        """Supply a fresh direction at next_at (or a later actual sample time).

        0 = unavailable, disagreement or no threshold, 1 = ZZZ up, 2 = down.
        execute() must re-price and apply all modeled trade guards at this time.
        """
        now = self.next_at if at is None else at
        if type(now) is not int or now < self.next_at or type(side) is not int or side not in (0, 1, 2):
            raise ValueError("Invalid observation time or side")
        if self._side and side != self._side:
            # Like resetObservation, clear only. Never reuse the previous
            # window or issue a replacement observation in this step.
            self._counts["resets"] += 1
            self._clear()
            result = "reset"
        elif side == 0 or now < self._eligible - DURATION - MAX_GAP:
            result = "idle"
        else:
            if self._last is not None and now - self._last > MAX_GAP:
                # observe() itself restarts a stale same-side window.
                self._counts["resets"] += 1
                self._clear()
            if self._execution is not None and now >= self._execution:
                accepted = execute()
                if type(accepted) is not bool:
                    raise ValueError("Expected explicit guarded decision")
                if accepted:
                    self.last_adjustment = now
                    self._eligible = now + self.interval
                    self._attempt = 0
                    result = "accepted"
                else:
                    # Controlled comparison backoff. The real keeper applies
                    # retry_after to confirmed reverts only. Model refusals
                    # wait at least that hour and require a new sampled window.
                    self._eligible = now + RETRY
                    result = "rejected"
                self._counts[result] += 1
                self._clear()
            else:
                if self._first is None:
                    self._first = now
                    self._side = side
                self._last = now
                self._counts["samples"] += 1
                if self._execution is not None:
                    result = "wait"
                elif now >= self._eligible and now - self._first >= DURATION:
                    self._execution = now + self._draw()
                    result = "delay"
                else:
                    result = "observe"
        self._counts["checks"] += 1
        self.next_at = self._next(now)
        return result
