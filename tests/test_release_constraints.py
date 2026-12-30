"""Exact planner checks; pure standard-library unittest."""
from __future__ import annotations

import itertools
import random
import unittest
from decimal import Decimal as D

from src.release_constraints import Feature, number, solve_release


def row(key, value, likely, high=None, requires=()):
    effort = {"likely": D(str(likely))}
    if high is not None:
        effort["high"] = D(str(high))
    return Feature(key, D(str(value)), effort, tuple(requires))


class ReleaseConstraintTests(unittest.TestCase):
    def test_original_unconstrained_knapsack_and_exact_decimal(self):
        result = solve_release([row("A", 1, "0.1"), row("B", 2, "0.2")], {"likely": D("0.3")})
        self.assertEqual(result.selected, ("A", "B"))
        self.assertEqual(result.value, D(3))
        self.assertEqual(result.effort, {"likely": D("0.3")})
        result = solve_release([row("A", 10, "1.04"), row("B", 20, "1.04")], {"likely": D("2.0")})
        self.assertEqual(result.selected, ("B",))

    def test_requires_transitive_and_mandatory_closure(self):
        features = [row("A", 12, 2, requires=("B",)), row("B", 0, 1, requires=("C",)), row("C", 0, 1)]
        result = solve_release(features, {"likely": D(4)}, mandatory=["A"])
        self.assertTrue(result.feasible)
        self.assertEqual(result.selected, ("A", "B", "C"))
        self.assertEqual(result.value, D(12))
        blocked = solve_release(features, {"likely": D(3)}, mandatory=["A"])
        self.assertFalse(blocked.feasible)
        self.assertIn("Mandatory closure exceeds", blocked.diagnostics[0])

    def test_deferral_explains_prerequisite_capacity_and_exclusion(self):
        features = [row("A", 10, 1), row("B", 60, 3, requires=("C",)), row("C", 0, 2)]
        p = solve_release(features, {"likely": D(3)}, mandatory=["A"], exclusions=[("A", "B")])
        self.assertEqual(p.selected, ("A",))
        self.assertIn("Requires unselected: C", p.deferred["B"])
        self.assertIn("Cannot add with exclusion A/B", p.deferred["B"])
        self.assertIn("Adding closure exceeds likely by 3", p.deferred["B"])
        no = solve_release(features, {"likely": D(10)}, mandatory=["A", "B"], exclusions=[("A", "B")])
        self.assertFalse(no.feasible)
        self.assertIn("Mandatory closure conflicts", no.diagnostics[0])

    def test_high_effort_guard_is_simultaneously_feasible(self):
        features = [row("A", 10, 2, 5), row("B", 9, 2, 2), row("C", 8, 2, 2)]
        p = solve_release(features, {"likely": D(4), "high": D(4)})
        self.assertEqual(p.selected, ("B", "C"))
        self.assertEqual(p.value, D(17))
        self.assertEqual(p.effort, {"likely": D(4), "high": D(4)})

    def test_tie_deterministic_and_uses_less_effort(self):
        p = solve_release([row("B", 10, 2), row("A", 10, 1), row("C", 10, 1)], {"likely": D(1)})
        self.assertEqual(p.selected, ("A",))
        q = solve_release([row("B", 10, 2), row("A", 10, 1)], {"likely": D(2)})
        self.assertEqual(q.selected, ("A",))
        empty = solve_release([row("A", 0, 1)], {"likely": D(2)})
        self.assertEqual(empty.selected, ())
        self.assertEqual(empty.value, D(0))

    def test_invalid_constraints_rejected(self):
        budget = {"likely": D(2)}
        for features, kwargs in [
            ([row("A", 5, 1, requires=("A",))], {}),
            ([row("A", 5, 1, requires=("B",)), row("B", 5, 1, requires=("A",))], {}),
            ([row("A", 5, 1, requires=("B",))], {}),
            ([row("A", 5, 1), row("A", 7, 1)], {}),
            ([row("A", 5, 1)], {"mandatory": ["B"]}),
            ([row("A", 5, 1)], {"exclusions": [("A", "B")]}),
            ([row("A", 5, 1)], {"exclusions": [("A", "A")]}),
            ([row("A", 5, 0)], {}),
            ([row("A", -1, 1)], {}),
            ([row("A", 5, 1, 2)], {}),
        ]:
            with self.subTest(features=features, kwargs=kwargs), self.assertRaises(ValueError):
                solve_release(features, budget, **kwargs)
        for bad in [float("nan"), float("inf"), -1, True, "0.00000000001"]:
            with self.assertRaises(ValueError):
                number(bad, "bad")
        with self.assertRaises(ValueError):
            solve_release([row(str(i), 1, 1) for i in range(21)], budget)

    def test_random_small_cases_equal_independent_enumeration(self):
        randomizer = random.Random(33)
        for case in range(120):
            n = randomizer.randrange(2, 8)
            ids = tuple(chr(65+i) for i in range(n))
            features = [row(key, randomizer.randrange(0, 6), randomizer.randrange(1, 5),
                            randomizer.randrange(4, 8), requires=[x for x in ids[:i] if randomizer.random() < .2])
                        for i, key in enumerate(ids)]
            budget = {"likely": D(randomizer.randrange(2, 14)), "high": D(randomizer.randrange(4, 20))}
            mandatory = [x for x in ids if randomizer.random() < .1]
            exclusions = [p for p in itertools.combinations(ids, 2) if randomizer.random() < .1]
            valid = []
            for size in range(n+1):
                for selected in itertools.combinations(ids, size):
                    have = set(selected)
                    if not set(mandatory) <= have or any(a in have and b in have for a, b in exclusions):
                        continue
                    included = [f for f in features if f.feature_id in have]
                    if any(not set(f.requires) <= have for f in included):
                        continue
                    cost = tuple(sum(f.effort[k] for f in included) for k in sorted(budget))
                    if any(c > budget[k] for c, k in zip(cost, sorted(budget), strict=True)):
                        continue
                    valid.append((-sum(f.value for f in included), cost, selected))
            result = solve_release(features, budget, mandatory=mandatory, exclusions=exclusions)
            with self.subTest(case=case):
                self.assertEqual(result.feasible, bool(valid))
                if valid:
                    expected = min(valid)
                    self.assertEqual(result.selected, expected[2])
                    self.assertEqual(result.value, -expected[0])
                    self.assertEqual(tuple(result.effort[k] for k in sorted(budget)), expected[1])


if __name__ == "__main__":
    unittest.main()
