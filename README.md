# 0/1 Knapsack Blitz — Fastest Solver Wins

`main.py` — Python 3.13, standard library only, no network.

## How it runs

Reads the single batch file in `/input/<id>.in`, writes answers to
`/output/<id>.out` under the same `<id>`. Never reads stdin (it is closed),
never prints answers to stdout (it is not read). Does not create or delete
`/output` — it only writes the one `.out` file inside it.

Input format: first line `T`, then per case a line `N W` followed by `N`
lines `weight value`. Output: `T` lines, one maximum total value per case.

## Design: per-case dispatcher

Every case is guaranteed to meet at least one of four bounds, so the solver
picks the cheapest exact method per case instead of one method for all:

| Case | Method | Cost |
|---|---|---|
| No usable items | `0` | O(1) |
| Total usable weight `<= W` (all fit) | sum of values | O(1) |
| `n * W <= 2,000,000` | DP over capacity | O(n·W) cells |
| `n * total_value <= 2,000,000` | DP over value (min weight per value) | O(n·V) cells |
| `n <= 30` | Meet in the middle | O(2^(n/2)) |
| None of the above (guaranteed not to happen) | Pareto-frontier fallback (linear merge, one pair per weight, at most W+1 pairs) | — |

Before dispatching, items heavier than `W` are dropped (never usable) and
items of value `0` are dropped (never change the answer). When several
methods apply, the dispatcher compares estimated cell/subset counts and
takes the cheapest — e.g. a small-`W` case with `n <= 30` takes the capacity
DP, a huge-`W` case with `n <= 30` takes meet-in-the-middle.

## Speed tricks

- **One-shot I/O:** the whole input is read and parsed at once
  (`data.split()` + `map(int, ...)`), answers joined and written in one
  `write()`. Per case, the item block is sliced out whole and turned into
  `(weight, value)` pairs with one list comprehension over `zip` of the
  even/odd slices (unusable items filtered in the same comprehension),
  with total weight/value from `sum()` — no per-pair Python loop.
- **Pareto-frontier fallback** merges linearly instead of re-sorting per
  item (both lists are already weight-sorted) and collapses equal weights
  to the max value, so the frontier holds at most W+1 pairs and cannot
  blow up on many same-weight items.
- **DP inner loops are list comprehensions**, not Python `for` loops:
  `dp[w:] = [max(dp[c], dp[c-w] + v) ...]`. The right-hand side is built
  from the pre-item table, so each item is used at most once (0/1, never
  fractional, never repeated).
- **Value DP** keeps `dp[x]` = minimum weight for value exactly `x`, and
  only updates values up to the running total.
- **Meet in the middle** enumerates subsets of each half with weight
  `<= W` only, sorts + prunes the left half to a Pareto frontier
  (strictly increasing values), then `bisect_right` for the best partner
  of each right subset — so a pair filling `W` exactly is found.
- **No dominance pruning across items.** (Removing an item dominated by
  another is *not* safe for 0/1 knapsack: the dominating item may itself
  be in the optimal set alongside the dominated one.)

## Traps avoided

No stdin/stdout use; every case answered (not just the first); no greedy
value/weight; no fractional knapsack; no item used twice; no single DP for
all cases; all-fit checked before any DP; `N = 0` and `W = 0` answer `0`.

## Testing locally

`gen_stress.py` (in the workdir, not the repo) generates synthetic batches
mirroring the hidden-test shapes, with expected outputs computed by an
independent Pareto-frontier reference:

```sh
python3 gen_stress.py ./stress   # writes *.in + *.expected.out
```

To run the solver on one batch the way the grader does, mount the batch
as the only file in `/input` and an empty dir as `/output` (e.g. with the
kit's `grade-local`, or a container bind-mount), then diff `/output/*.out`
against the `.expected.out`. The kit's public examples live in
`../u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-kit/examples/`.
