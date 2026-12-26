# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE

import itertools
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

from path_lifts import Lifts, MissingEdge


def brute(base, moves, optional):
    """Definition only. No graph decomposition or counting formula."""
    required = (set(base) | set(moves.values())) - optional
    slots = [(x, moves[x]) if x in moves else (x,) for x in base]
    return {
        seq
        for seq in itertools.product(*slots)
        if len(set(seq)) == len(seq) and required <= set(seq)
    }


class LiftTests(unittest.TestCase):
    def test_shared_suffix(self):
        p = Lifts("sabt", {"a": "b", "b": "c"}, optional="ab")
        self.assertEqual(p.roots, {"c": ("b", "a")})
        self.assertEqual(list(p), [tuple("sact"), tuple("sbct")])
        self.assertEqual(p.weight_sum({"a": 2, "b": 3}), 9)
        self.assertEqual(p.paired("sact"), tuple("sbct"))
        self.assertEqual(p.rank("sbct"), 1)

    def test_cycles_with_feeders_and_a_fixed_sink(self):
        p = Lifts(
            "abcdex", {"a": "b", "b": "a", "c": "a", "d": "c", "e": "x"}, optional="ced"
        )
        self.assertEqual(p.cycles, (("a", "b"),))
        self.assertEqual(list(p), [tuple("abcdex"), tuple("bacdex")])
        self.assertEqual(p.weight_sum({"a": -1, "e": 44}), 0)

    def test_zero_step_and_no_solution(self):
        p = Lifts("a", {"a": "b"}, optional="b")
        self.assertEqual(list(p), [("a",)])
        self.assertEqual(p.weight_sum({"a": 0}), 1)
        p = Lifts("a", {"a": "b"})
        self.assertEqual(p.count, 0)
        self.assertEqual(p.weight_sum({}), 0)
        self.assertEqual(list(p), [])
        with self.assertRaises(IndexError):
            p.at(0)
        with self.assertRaises(ValueError):
            p.rank("a")
        self.assertEqual(list(Lifts([], {})), [()])

    def test_invalid_inputs(self):
        nan = float("nan")
        with self.assertRaises(ValueError):
            Lifts([nan], {nan: nan})
        with self.assertRaises(ValueError):
            Lifts([0], {0: nan})
        with self.assertRaises(TypeError):
            Lifts([0], [(0, 1), (0, 2)])
        for base, moves, optional in [
            ("aa", {}, ""),
            ("ab", {"a": "a"}, ""),
            ("a", {"b": "c"}, ""),
            ("a", {}, "q"),
        ]:
            with self.assertRaises(ValueError):
                Lifts(base, moves, optional=optional)
        p = Lifts("ab", {"a": "c", "b": "c"}, optional="abc")
        for index in (-1, 3):
            with self.assertRaises(IndexError):
                p.at(index)
        for word in ("aa", "cc", "ba", "abx", "a", "xy"):
            with self.assertRaises(ValueError):
                p.rank(word)
        with self.assertRaises(ValueError):
            p.paired("ab")
        with self.assertRaises(ValueError):
            p.weight_sum({"unused": 4})

    def test_deep_and_wide(self):
        n = 10_000
        p = Lifts(range(n), {x: x + 1 for x in range(n)}, optional=[0, n])
        self.assertEqual(p.count, 2)
        self.assertEqual(p.at(1), tuple(range(1, n + 1)))
        self.assertEqual(p.weight_sum({0: -1}), 0)
        q = Lifts(range(2000), {x: x ^ 1 for x in range(2000)})
        self.assertEqual(q.count, 2**1000)
        self.assertEqual(q.rank(q.at(2**999 + 1)), 2**999 + 1)

    def test_exhaustive(self):
        # Every labelled instance through three slots, including fresh targets.
        checked = 0
        for n in range(4):
            base = tuple(range(n))
            for extra in range(n + 1):
                labels = range(n + extra)
                for image in itertools.product(labels, repeat=n):
                    if set(labels) - set(base) - set(image):
                        continue
                    moves = {x: y for x, y in enumerate(image) if x != y}
                    weights = {x: x - 1 for x in moves}
                    for mask in range(1 << len(labels)):
                        optional = {x for x in labels if mask & (1 << x)}
                        p = Lifts(base, moves, optional=optional)
                        expected = brute(base, moves, optional)
                        self.assertEqual(p.count, len(expected))
                        self.assertEqual(set(p), expected)
                        self.assertEqual(
                            p.weight_sum(weights),
                            sum(
                                math.prod(
                                    weights[x] for x, y in enumerate(seq) if x != y
                                )
                                for seq in expected
                            ),
                        )
                        for i, seq in enumerate(p):
                            self.assertEqual(p.rank(seq), i)
                            if p.count % 2 == 0:
                                mate = p.paired(seq)
                                self.assertNotEqual(mate, seq)
                                self.assertIn(mate, expected)
                                self.assertEqual(p.paired(mate), seq)
                        checked += 1
        self.assertEqual(checked, 2055)


class PathTests(unittest.TestCase):
    def test_correlated_adjacent_slots(self):
        p = Lifts("sabt", {"a": "b", "b": "a"})
        edges = {("s", "a"), ("a", "b"), ("b", "t"), ("s", "b"), ("a", "t")}
        # The two slots must switch together. Neither loop is needed.
        p.check_path(edges)
        with self.assertRaises(MissingEdge) as caught:
            p.check_path(edges, directed=True)
        self.assertEqual(caught.exception.sequence, tuple("sbat"))
        self.assertEqual(caught.exception.slot, 1)
        p.check_path(edges | {("b", "a")}, directed=True)

    def test_requirements(self):
        with self.assertRaises(ValueError):
            Lifts([], {}).check_path([])
        Lifts([1], {}).check_path([])
        with self.assertRaises(ValueError):
            Lifts("ab", {"a": "b"}).check_path([("a", "b")])
        p = Lifts("sat", {"a": "x"})
        p.check_path([("s", "a"), ("a", "t")])
        with self.assertRaises(MissingEdge) as caught:
            p.check_path([])
        self.assertEqual(caught.exception.kind, "base")

    def test_exact_witness(self):
        base = tuple("sabcdt")
        for moves in (
            {"a": "b", "b": "c", "c": "x", "d": "x"},
            {"a": "x", "b": "y", "c": "b", "d": "a"},
            {"a": "b", "b": "a", "c": "d", "d": "c"},
        ):
            optional = set(base) | set(moves.values())
            p = Lifts(base, moves, optional=optional)
            words = brute(base, moves, optional)
            edges = {edge for seq in words | {base} for edge in itertools.pairwise(seq)}
            p.check_path(edges, directed=True)
            for edge in edges:
                with self.assertRaises(MissingEdge) as caught:
                    p.check_path(edges - {edge}, directed=True)
                error = caught.exception
                self.assertEqual(error.sequence[error.slot : error.slot + 2], edge)
                if error.kind == "lift":
                    self.assertIn(error.sequence, words)
                else:
                    self.assertEqual(error.sequence, base)


class CliTests(unittest.TestCase):
    def run_tool(self, *args, data=None):
        return subprocess.run(
            [sys.executable, "-B", "-m", "path_lifts", *args],
            check=False,
            text=True,
            input=data,
            capture_output=True,
        )

    def test_examples(self):
        for name, total in [("shared", 2), ("cycle", 6)]:
            f = Path(__file__).resolve().parents[1] / "examples" / (name + ".json")
            proc = self.run_tool(str(f), "--index", "0")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["count"], str(total))
            self.assertTrue(out["path_checked"])
            if name == "shared":
                self.assertEqual(out["weight_sum"], "9")

    def test_reject_bad_input(self):
        for data in (
            '{"base":[true]}',
            '{"base": [],"base":[]}',
            '{"base":[1],"typo":[]}',
            '{"base":[1],"moves":[[1,3],[1,4]]}',
            '{"base":1}',
            '{"base":[],"directed":true}',
            '{"base":[1,2],"edges":[]}',
            '{"base":[1],"weights":[[1,"bad"]]}',
        ):
            proc = self.run_tool("-", data=data)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
