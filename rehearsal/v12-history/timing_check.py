"""Focused controls for the offline paired-path clock. Run directly with -B."""
import unittest

from timing import Timing


class ClockChecks(unittest.TestCase):
    def until(self, clock, event, side=1):
        for _ in range(800):
            now = clock.next_at
            result = clock.step(side, lambda: event != "rejected")
            self.assertGreater(clock.next_at, now)
            if result == event:
                return now
            self.assertNotIn(result, ("accepted", "rejected"))
        self.fail(f"missing {event}")

    def test_exact_enrollment_and_paired_draws(self):
        delays = []
        for interval in (43200, 172800):
            clock = Timing(100, "paired", interval)
            arm = []
            for _ in range(4):
                due = clock.last_adjustment + interval
                first = self.until(clock, "observe")
                self.assertEqual(first, due - 900)
                for expected in (first + 240, first + 480, first + 600, first + 840):
                    self.assertEqual(clock.next_at, expected)
                    self.assertEqual(clock.step(1, self.fail), "observe")
                self.assertEqual(clock.next_at, due)
                self.assertEqual(clock.step(1, self.fail), "delay")
                delta = self.until(clock, "accepted") - due
                self.assertTrue(60 <= delta <= 300)
                self.assertNotIn(delta, arm[-1:])
                arm.append(delta)
            delays.append(arm)
        self.assertEqual(*delays)

    def test_readiness_after_cooldown_and_reversal(self):
        for side in (0, 2):
            clock = Timing(0, "renew")
            while clock.next_at <= 43200:
                self.assertEqual(clock.step(0, self.fail), "idle")
            first = clock.next_at
            self.assertEqual(self.until(clock, "delay"), first + 600)
            self.assertEqual(clock.step(side, self.fail), "reset")
            renewed = clock.next_at
            self.assertEqual(self.until(clock, "delay", 2), renewed + 600)
            self.assertEqual(clock.summary()["resets"], 1)

    def test_exact_gap_and_late_execution(self):
        for gap in (300, 301):
            clock = Timing(0, "late")
            due = self.until(clock, "delay")
            if gap == 300:
                self.assertEqual(clock.step(1, lambda: True, at=due + gap), "accepted")
            else:
                self.assertEqual(clock.step(1, self.fail, at=due + gap), "observe")
                self.assertEqual(self.until(clock, "delay"), due + gap + 600)

    def test_during_jitter_and_at_execution(self):
        for i in range(64):
            clock = Timing(0, str(i))
            due = self.until(clock, "delay")
            if clock.next_at == due + 240 and clock.step(1, lambda: True) == "wait":
                self.assertTrue(due + 240 < clock.next_at <= due + 300)
                self.assertEqual(clock.step(0, self.fail), "reset")
                return
        self.fail("long jitter missing")

    def test_rejection_backoff_and_fresh_window(self):
        clock = Timing(0, "guard")
        refused = self.until(clock, "rejected")
        self.assertEqual(clock.last_adjustment, 0)
        self.assertEqual(self.until(clock, "observe"), refused + 2700)
        self.assertEqual(self.until(clock, "delay"), refused + 3600)
        self.assertGreaterEqual(self.until(clock, "accepted"), refused + 3660)
        self.assertEqual(clock.summary()["rejected"], 1)
        self.assertEqual(clock.summary()["accepted"], 1)


if __name__ == "__main__":
    unittest.main()
