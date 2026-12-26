# Counting injective substitutions

[English guide](README.md) · [中文说明](README.zh-CN.md)

## Model

Fix a finite sequence $Q$ of distinct labels with label set $B$. A partial function $f$ on $B$ specifies at most one alternative per slot. We require $f(x)\ne x$ wherever defined. Let $U=B\cup\operatorname{im} f$, let $Y=U\setminus B$ be the new labels and let $R\subseteq U$ be the labels allowed to be absent.

In the slot originally occupied by $x$, independently propose either $x$ or $f(x)$ if available. Call the resulting sequence a **lift** if it is injective and covers $U\setminus R$. Changes are simultaneous. Two lifts differ if their output sequences differ. In particular there are no hidden parallel-edge multiplicities.

Draw one arrow $x\to f(x)$ per alternative. This directed graph describes changes of labels. An optional graph for testing adjacency of output sequences plays a separate role.

## Product rule

For $y\in Y$, put $A_y=\{r\in R : f^j(r)=y\text{ for some }j\ge 0\}$. The zero-step case includes $y$ itself if allowed. Write $\mathcal C$ for the directed cycles. Then the number of lifts is

$$
N=2^{|\mathcal C|}\prod_{y\in Y}|A_y|.
$$

A zero factor makes the whole product zero. With no factors there is exactly one lift, including for the empty sequence.

### Proof by a reversible construction

Mark the arrows whose slots change in a given lift. At most one marked arrow enters a label because the output is injective. If a marked arrow enters $x\in B$, the original slot at $x$ must also change, or $x$ occurs twice. Thus each maximal nonempty marked component is a chain ending outside $B$ or a complete directed cycle. A chain cannot enter a marked cycle since its first contact would have two marked predecessors.

A chain starts at an omitted label, which must be optional. A new label with no marked incoming arrow is itself omitted, so it must be optional too. Record it as a chain of length zero. This assigns exactly one member of $A_y$ to every $y\in Y$. Each directed cycle independently has either all arrows marked or none. In particular a branch feeding a cycle can never move. The same holds for branches leading to an occupied label with no alternative.

Conversely, select one $r_y\in A_y$ for each new label. Mark its unique chain to $y$, and mark any subset of complete cycles. Chains to different targets cannot meet, because meeting would force a common continuation. None meets a cycle. Each positive-length chain replaces its first label by its last in the set of labels present, with all intermediate labels still present exactly once. A zero-step choice leaves its new label absent. A cycle permutes its own labels. Hence all omitted labels are allowed and the result is injective.

The constructions undo each other. A pair of candidate chains sharing a tail to the **same** target gives two possible starting labels, never two simultaneous chains. This proves the formula.

## Weights and parity

Give changing slot $x$ integer weight $w_x$ and keeping it weight one. Let $P(r,y)$ consist of the move sources along the chain from $r$ up to, but excluding, $y$. Summing products over lifts gives

$$
Z=\prod_{y\in Y}\left(\sum_{r\in A_y}\prod_{x\in P(r,y)}w_x\right)
\prod_{C\in\mathcal C}\left(1+\prod_{x\in C}w_x\right).
$$

The bijection proves this identity by distributivity. For each tree, accumulate $h(v)=\mathbf{1}_{v\in R}+\sum_{x:f(x)=v} w_x h(x)$ from the leaves to the terminal. Its factor is $h(y)$. This visits shared tails only once.

At unit weights, if $N$ is positive and even, some factor has even size. Number its choices from zero and exchange $0$ with $1$, $2$ with $3$, and so on. Fix all other choices. This is a fixed-point-free involution on lifts. It certifies even cardinality, with no requirement that arbitrary weights cancel.

## Index and graph verification

Order new targets by first appearance among moves read in base order. Traverse each incoming tree in preorder, considering the target first and visiting children in base order. Record optional labels in this order. The optional labels under any node occupy one contiguous interval in that list. A slot moves exactly when the chosen label lies in its interval. A cycle contributes a binary digit shared by all its slots. Other slots are fixed.

Use the resulting factors as mixed-radix digits with the first tree varying fastest, followed by cycles in order of discovery. A valid output identifies the omitted label of each tree and the state of each cycle. These are its digits. Re-render and compare to reject invalid proposed outputs.

For a nonempty base and a graph $G$, require fixed endpoints and check the base edges directly. To certify every lift as a simple path in $G$, inspect each neighboring pair of slots. Each value is supported by at most two intervals of one digit, since staying uses the complement of the moving interval. Independent digits can attain any two supported values simultaneously. For a shared digit the supporting intervals must intersect. When $N>0$, any such local choice extends globally by taking arbitrary values for the other digits. It follows that precisely these pairs of labels must be edges. A missing edge produces an explicit witness by choosing digits in the indicated intervals. When $N=0$ the universal check on lifts is vacuous.

This argument checks even adjacent, correlated substitutions without assuming all local edits can occur together. The initial injectivity proof gives simplicity. For directed graphs the test uses the left-to-right orientation.

## Complexity and scope

With $n=|B|$, all moves, vertices and intervals occupy $O(n)$ space. Each of construction, indexing, ranking and weight evaluation uses $O(n)$ dictionary and arithmetic operations. The graph check uses $O(n+|E|)$ such operations and space. These bounds assume expected constant-time hashing and count arithmetic operations, **not** bit operations. Enumerating all outputs costs at least their total size.

The rule counts outputs of this model. To apply it to a separate restoration map, prove a bijection between that map's preimages and the permitted slot edits. In particular, if different edge labels can give the same slot values, vertex sequences alone need not capture their multiplicity.

## Context

Choosing one label per slot injectively is a restricted system of distinct representatives. Each component of a finite single-successor graph has at most one directed cycle. Related tree and single-cycle structure occurs in two-choice allocation, for example in [Drmota and Kutzelnigg, *A Precise Analysis of Cuckoo Hashing*](https://www.dmg.tuwien.ac.at/drmota/cuckoohash.pdf). For context on graph parity and pairing, see [Cameron and Thomassen, *Cycles containing all the odd-degree vertices*](https://doi.org/10.1016/j.jctb.2019.12.003). The argument here is self-contained. No claim of priority is made.
