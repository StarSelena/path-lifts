# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE

"""Exact counting and random access for injective, single-successor lifts."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Hashable, Iterable, Iterator, Mapping
from decimal import Decimal
from math import prod
from operator import eq
from operator import index as as_index
from types import MappingProxyType
from typing import Generic, NamedTuple, TypeVar

V = TypeVar("V", bound=Hashable)


class MissingEdge(ValueError):
    """A concrete failure of the graph check. The edge starts at slot i."""

    def __init__(self, kind: str, i: int, sequence: tuple[Hashable, ...]):
        self.kind = kind
        self.slot = i
        self.sequence = sequence
        u, v = sequence[i : i + 2]
        super().__init__(f"missing {kind} edge at slot {i}: {u!r} -> {v!r}")


class _Rule(NamedTuple):
    """Move this slot when the indicated digit is in [lo, hi)."""

    digit: int
    lo: int
    hi: int


def _cycles(base: tuple[V, ...], moves: dict[V, V]) -> Iterator[tuple[V, ...]]:
    seen: set[V] = set()
    for start in base:
        if start in seen or start not in moves:
            continue
        walk: list[V] = []
        here: dict[V, int] = {}
        x = start
        while x in moves and x not in seen:
            seen.add(x)
            here[x] = len(walk)
            walk.append(x)
            x = moves[x]
        if x in here:
            yield tuple(walk[here[x] :])


class Lifts(Generic[V]):
    """Index all distinct-label outputs of a fixed sequence of binary slots.

    Each base label x can stay put or take moves[x] if present. Every
    label in the base or move targets must occur unless listed in optional.
    Labels need stable hashes and reflexive equality. Iteration follows at(i).
    """

    def __init__(
        self,
        base: Iterable[V],
        moves: Mapping[V, V],
        *,
        optional: Iterable[V] = (),
    ) -> None:
        if not isinstance(moves, Mapping):
            raise TypeError("moves must map each source to one target")
        self._base = tuple(base)
        self._moves = dict(moves)
        # NaN-like labels break the inverse relation between rank and at.
        if not all(eq(v, v) for v in self._base) or not all(
            eq(v, v) for v in self._moves.values()
        ):
            raise ValueError("labels must equal themselves")
        present = set(self._base)
        allowed = set(optional)
        if len(present) != len(self._base):
            raise ValueError("base labels must be distinct")
        if not self._moves.keys() <= present:
            raise ValueError("every move source must occur in base")
        if not allowed <= present.union(self._moves.values()):
            raise ValueError("optional labels must occur in base or as targets")

        # Index in base order, independently of mapping and set iteration order.
        incoming: dict[V, list[V]] = {}
        for x in self._base:
            if x in self._moves:
                y = self._moves[x]
                if x == y:
                    raise ValueError("a move must change its label")
                incoming.setdefault(y, []).append(x)

        self._rules: dict[V, _Rule] = {}
        self._preorder: list[V] = []
        roots: dict[V, tuple[V, ...]] = {}
        for sink in incoming:
            if sink in present:
                continue
            # A reverse subtree occupies one interval of the optional labels.
            # Use an explicit stack so long chains need no recursion limit.
            choices: list[V] = []
            stack = [(sink, -1)]
            while stack:
                v, lo = stack.pop()
                if lo == -1:
                    self._preorder.append(v)
                    stack.append((v, len(choices)))
                    if v in allowed:
                        choices.append(v)
                    for child in reversed(incoming.get(v, [])):
                        stack.append((child, -1))
                elif v in present and lo < len(choices):
                    self._rules[v] = _Rule(len(roots), lo, len(choices))
            roots[sink] = tuple(choices)

        self._roots = MappingProxyType(roots)
        self._cycles = tuple(_cycles(self._base, self._moves))
        for digit, cycle in enumerate(self._cycles, len(roots)):
            for x in cycle:
                self._rules[x] = _Rule(digit, 1, 2)
        self._sizes = tuple(map(len, roots.values())) + (2,) * len(self._cycles)
        self._count = prod(self._sizes)

    @property
    def roots(self) -> Mapping[V, tuple[V, ...]]:
        """For each new target, the labels that can be omitted in its tree."""
        return self._roots

    @property
    def cycles(self) -> tuple[tuple[V, ...], ...]:
        """Nontrivial directed cycles, in base discovery order."""
        return self._cycles

    @property
    def count(self) -> int:
        """Exact number of outputs, with the empty product equal to one."""
        return self._count

    def _digits(self, i: int) -> list[int]:
        i = as_index(i)
        if not 0 <= i < self._count:
            raise IndexError("lift index out of range")
        digits = []
        for size in self._sizes:
            i, digit = divmod(i, size)
            digits.append(digit)
        return digits

    def _render(self, digits: list[int]) -> tuple[V, ...]:
        output = []
        for x in self._base:
            rule = self._rules.get(x)
            if rule and rule.lo <= digits[rule.digit] < rule.hi:
                x = self._moves[x]
            output.append(x)
        return tuple(output)

    def at(self, i: int) -> tuple[V, ...]:
        """Return the zero-based lift at i without enumerating earlier ones."""
        return self._render(self._digits(i))

    def __iter__(self) -> Iterator[tuple[V, ...]]:
        for i in range(self._count):
            yield self.at(i)

    def rank(self, lift: Iterable[V]) -> int:
        """Validate an output and return the inverse of at()."""
        seq = tuple(lift)
        if len(seq) != len(self._base) or self._count == 0:
            raise ValueError("not a valid lift")
        used = set(seq)
        digits = []
        for choices in self._roots.values():
            for i, root in enumerate(choices):
                if root not in used:
                    digits.append(i)
                    break
            else:
                raise ValueError("missing label is not an optional root")
        output = dict(zip(self._base, seq))
        digits.extend(int(output[c[0]] != c[0]) for c in self._cycles)
        if self._render(digits) != seq:
            raise ValueError("not a valid lift")
        result = 0
        for size, digit in zip(reversed(self._sizes), reversed(digits)):
            result = result * size + digit
        return result

    def paired(self, lift: Iterable[V]) -> tuple[V, ...]:
        """Return the fixed-point-free partner when the count is positive even."""
        if self._count == 0 or self._count % 2:
            raise ValueError("pairing needs a positive even count")
        digits = self._digits(self.rank(lift))
        for i, size in enumerate(self._sizes):
            if size % 2 == 0:
                digits[i] ^= 1
                break
        return self._render(digits)

    def weight_sum(self, weights: Mapping[V, int]) -> int:
        """Sum products of moved-slot weights. Unspecified weights are one."""
        if not weights.keys() <= self._moves.keys():
            raise ValueError("weights must be keyed by move sources")
        costs = {v: as_index(w) for v, w in weights.items()}
        if not self._count:
            return 0
        # Fold towards each sink, summing the products on alternative chains.
        totals: dict[V, int] = {}
        for choices in self._roots.values():
            for root in choices:
                totals[root] = 1
        for x in reversed(self._preorder):
            if x in self._moves:
                y = self._moves[x]
                totals[y] = totals.get(y, 0) + totals.get(x, 0) * costs.get(x, 1)
        result = prod(totals[t] for t in self._roots)
        for cycle in self._cycles:
            result *= 1 + prod(costs.get(x, 1) for x in cycle)
        return result

    def _options(self, x: V) -> Iterator[tuple[V, _Rule]]:
        """Each possible value with a nonempty digit interval supporting it."""
        rule = self._rules.get(x)
        if rule is None:
            yield x, _Rule(-1, 0, 1)
            return
        d, lo, hi = rule
        if lo:
            yield x, _Rule(d, 0, lo)
        yield self._moves[x], rule
        if hi < self._sizes[d]:
            yield x, _Rule(d, hi, self._sizes[d])

    def check_path(
        self, edges: Iterable[tuple[V, V]], *, directed: bool = False
    ) -> None:
        """Require a base path with fixed endpoints and edges for every lift.

        Raises ValueError on failure. No lift is silently filtered out.
        """
        if not isinstance(directed, bool):
            raise TypeError("directed must be a boolean")
        if not self._base:
            raise ValueError("a path needs at least one vertex")
        if self._base[0] in self._moves or self._base[-1] in self._moves:
            raise ValueError("path endpoints must have no moves")
        graph = {(u, v) for u, v in edges}
        if not directed:
            graph |= {(v, u) for u, v in graph}
        for i, (a, b) in enumerate(zip(self._base, self._base[1:])):
            if (a, b) not in graph:
                raise MissingEdge("base", i, self._base)
            if self._count == 0:
                continue
            for u, left in self._options(a):
                for v, right in self._options(b):
                    if left.digit == right.digit and (
                        left.hi <= right.lo or right.hi <= left.lo
                    ):
                        continue
                    if (u, v) not in graph:
                        # Choose the first digit in each required interval.
                        # With a shared factor we need their intersection.
                        digits = [0] * len(self._sizes)
                        for support in (left, right):
                            d = support.digit
                            if d >= 0:
                                digits[d] = max(digits[d], support.lo)
                        raise MissingEdge("lift", i, self._render(digits))


Label = str | int


def _label(x: object) -> Label:
    if isinstance(x, (str, int)) and not isinstance(x, bool):
        return x
    raise ValueError("JSON labels must be strings or integers")


def _labels(xs: object, name: str) -> list[Label]:
    if not isinstance(xs, list):
        raise TypeError(f"{name} must be an array")
    return [_label(x) for x in xs]


def _pairs(xs: object, name: str) -> Iterator[tuple[Label, Label]]:
    if not isinstance(xs, list):
        raise TypeError(f"{name} must be an array of pairs")
    for pair in xs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"{name} must contain pairs")
        yield _label(pair[0]), _label(pair[1])


def _solve(data: object, index: int | None) -> dict[str, object]:
    fields = {"base", "moves", "optional", "edges", "directed", "weights"}
    if not isinstance(data, dict) or "base" not in data:
        raise ValueError("expected a JSON object containing base")
    if data.keys() - fields:
        raise ValueError(f"unknown fields: {sorted(data.keys() - fields)}")
    moves = {}
    for x, y in _pairs(data.get("moves", []), "moves"):
        if x in moves:
            raise ValueError(f"duplicate move source {x!r}")
        moves[x] = y
    lifts = Lifts(
        _labels(data["base"], "base"),
        moves,
        optional=_labels(data.get("optional", []), "optional"),
    )
    result: dict[str, object] = {
        "count": str(Decimal(lifts.count)),
        "roots": list(lifts.roots.items()),
        "cycles": lifts.cycles,
    }
    if "directed" in data and "edges" not in data:
        raise ValueError("directed requires edges")
    if "edges" in data:
        directed = data.get("directed", False)
        if not isinstance(directed, bool):
            raise ValueError("directed must be true or false")
        lifts.check_path(_pairs(data["edges"], "edges"), directed=directed)
        result["path_checked"] = True
    if "weights" in data:
        weights = {}
        for x, w in _pairs(data["weights"], "weights"):
            if x in weights or not isinstance(w, int):
                raise ValueError("weights must give one integer per supplied source")
            weights[x] = w
        result["weight_sum"] = str(Decimal(lifts.weight_sum(weights)))
    if index is not None:
        result["lift"] = lifts.at(index)
    return result


def _object(items: list[tuple[str, object]]) -> dict[str, object]:
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate JSON field")
    return obj


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="JSON instance, or - for standard input")
    parser.add_argument("--index", type=int, help="also return the zero-based lift")
    args = parser.parse_args()
    try:
        if args.file == "-":
            data = json.load(sys.stdin, object_pairs_hook=_object)
        else:
            with open(args.file, encoding="utf-8-sig") as stream:
                data = json.load(stream, object_pairs_hook=_object)
        print(json.dumps(_solve(data, args.index)))
    except MissingEdge as exc:
        parser.error(f"{exc}. Witness: {json.dumps(exc.sequence)}")
    except (OSError, IndexError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
