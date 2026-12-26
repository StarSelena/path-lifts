# Path Lifts

[简体中文](README.zh-CN.md) · [Counting proof](MATH.md) · [MITNC-1.1](LICENSE)

Count the ways to edit a sequence without repeating a vertex or losing a required one. Each position may keep its label or switch to one specified alternative. When the sequence is a path, you can also check that **every** valid edit keeps all the necessary edges.

The count can be much larger than memory. Pick any answer by its index, recover its index, or exhibit a cancellation partner without listing the others. Python 3.10+ with no runtime dependencies.

## A shared tail

Start with the directed path `s → a → b → t`. Allow `a → b` and `b → c` as **substitutions**, and require `c`. Either `a` or `b` may be absent. Both slots can change at once.

| First slot | Second slot | Output | Decision |
| --- | --- | --- | --- |
| a | b | s a b t | Missing c |
| a | c | s a c t | Valid |
| b | b | s b b t | Repeated b |
| b | c | s b c t | Valid |

The two valid outputs share the last substitution. One omits `a`, the other omits `b`. Counting possible omissions gives the answer directly.

```python
from path_lifts import Lifts

p = Lifts("sabt", {"a": "b", "b": "c"}, optional={"a", "b"})
assert p.count == 2
assert p.roots == {"c": ("b", "a")}
assert p.at(0) == tuple("sact")
assert p.paired(p.at(0)) == tuple("sbct")
assert p.rank("sbct") == 1
assert p.weight_sum({"a": 2, "b": 3}) == 9  # 3 + 2*3

edges = [
    ("s", "a"),
    ("a", "b"),
    ("b", "t"),
    ("s", "b"),
    ("a", "c"),
    ("b", "c"),
    ("c", "t"),
]
p.check_path(edges, directed=True)
```

## Run it

```sh
git clone https://github.com/StarSelena/path-lifts.git
cd path-lifts
python -m path_lifts examples/shared.json --index 0
python -m path_lifts examples/cycle.json --index 5
python -m unittest discover -s tests -v
```

The first example returns two lifts and weight sum 9. The second combines a two-cycle and three possible omissions for a total of six lifts. For use outside the checkout, run `python -m pip install .` or copy [path_lifts.py](path_lifts.py) with the license. Installation adds the `path-lifts` command.

## What is counted?

The universe consists of the distinct `base` labels and every target in `moves`. Each source must be on the base and have just one alternative, different from itself. Evaluate all substitutions **simultaneously**. A lift has distinct labels and contains every label in the universe except those allowed to be absent by `optional`. An optional label may still appear.

Draw an arrow for each possible substitution. Every target outside the base needs a choice of one optional label in its incoming tree to omit. The target can itself be that choice. Each directed cycle can stay or turn as a whole. Thus the count is

$$
2^{\text{number of cycles}} \prod_{\text{new targets }y}
\big|\text{optional labels reaching } y\big|.
$$

This is a restricted family of equal-length sequences. The tool does **not** count arbitrary simple paths in an input graph. The [proof](MATH.md) explains the bijection, weighting, and edge check.

## Python API

`Lifts(base, moves, *, optional=())` accepts a sequence or iterable, a mapping, and an iterable respectively. Use hashable labels with stable equality, such as strings, integers or tuples. Python-equal keys like `1` and `True` denote the same label. Inputs are copied at construction. Unknown optional labels, self-moves, and duplicate base labels are errors.

| Operation | Result |
| --- | --- |
| `p.count` | Exact integer. Zero means no valid outputs. |
| `p.roots`, `p.cycles` | Ordered choices for each fresh target and the directed cycles. An empty choice list explains a zero count. |
| `p.at(i)` | Output tuple at zero-based index `i`. Negative or out-of-range indices raise `IndexError`. |
| `p.rank(seq)` | Inverse of `at`. Raises `ValueError` for an invalid sequence. |
| `p.paired(seq)` | For a positive even count, swap adjacent choices in the first even factor. Applying twice restores the sequence. |
| `p.weight_sum(weights)` | Sum the products of integer weights of changed slots. Key by source label. Missing weights default to 1. |
| `p.check_path(edges, directed=False)` | Pass `directed` by keyword. Check base and all lifts. Returns `None` on success. |
| `for seq in p` | Lazy iteration in index order. Can still take exponential time. |

For a uniform sample when `p.count > 0`, use `p.at(random.randrange(p.count))` after `import random`. For a signed count by number of changes, use `p.weight_sum({x: -1 for x in moves})`.

### Graph checks

Use a nonempty base with no moves declared at either endpoint. Supply edge pairs. The graph must contain the base path even if the base omits a required label. The check accepts adjacent moving slots and tests only pairs of values that can coexist. When there are zero lifts it checks the base alone.

If an edge is missing, `MissingEdge` (a `ValueError`) carries `kind`, `sequence` and `slot`. Inspect `sequence[slot:slot+2]` to see the failure. A failure leaves the original count unchanged. Counting the subset surviving arbitrary edge constraints would be a different problem.

### JSON input

Run `python -m path_lifts FILE [--index I]`, or supply `-` for standard input. See [shared.json](examples/shared.json). Use string or integer labels. Only `base` is mandatory.

| Field | Shape |
| --- | --- |
| `base`, `optional` | Arrays of labels |
| `moves` | Array of `[source, target]` pairs with distinct sources |
| `edges` | Optional array of vertex pairs. Supplying it enables the graph check. |
| `directed` | Boolean, default `false`, only with `edges` |
| `weights` | Optional array of `[source, integer]` pairs |

The result is JSON. Counts and weight sums are decimal strings to preserve large integers across languages. A zero count is a successful result unless an index was requested. Input or validation errors exit with status 2.

## Verification and cost

The tests compare against direct enumeration on **2,055** small instances, check graph failures, and exercise a 10,000-step chain and a space of $2^{1000}$ outputs. Index construction takes linear space and a linear number of dictionary and arithmetic operations. A path check adds linear work in the number of supplied edges. Large integers cost more than machine words.

[Mathematical background and limitations](MATH.md) · [MITNC-1.1 license](LICENSE)
