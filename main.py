#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- fastest exact solver (Python 3.13, stdlib only).

Reads the single batch file in /input/<id>.in and writes the answers to
/output/<id>.out.  Standard input is closed and standard output is not read,
so this program never touches either.

Method: a per-case dispatcher.  Every case is guaranteed to meet at least one
of four bounds, so the dispatcher picks the cheapest exact method for the
case at hand:

  (4) all usable items fit            -> answer is their total value, O(1)
  (1) n * W <= 2,000,000              -> DP over capacity
  (2) n * total_value <= 2,000,000    -> DP over value (min weight per value)
  (3) n <= 30                         -> meet in the middle (subset lists + bisect)

Items heavier than W can never be taken and items of value 0 can never
change the answer, so both are dropped before dispatching.  No item is ever
taken twice: the capacity/value DPs build each new table from the pre-item
table, and meet-in-the-middle enumerates each subset once.

Speed notes: the whole input is read and parsed in one go (bytes split +
map(int, ...)); the DP inner loops are single list comprehensions (C-speed
iteration, one slice assignment per item) instead of Python-level loops.
"""

import os
from bisect import bisect_right

_LIMIT = 2_000_000
_INF = 1 << 62


def cap_dp(items, W):
    """Max value with total weight <= W, DP over capacity.

    dp[c] = best value with weight at most c.  One list comprehension per
    item: newdp[c] = max(dp[c], dp[c-w] + v) for c in [w, W].  The pair
    (dp[c], dp[c-w]) comes from zip(dp[w:], dp), and the right-hand side is
    built entirely from the pre-item dp, so each item is used at most once.
    """
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = [a if a >= b + v else b + v
                  for a, b in zip(dp[w:], dp)]
    return dp[W]


def val_dp(items, W, V):
    """Max value with total weight <= W, DP over value.

    dp[x] = minimum weight achieving value exactly x (W+1 if unreachable).
    Only values up to the running total are reachable, so the updated slice
    is capped at that total.  The answer is the largest x with dp[x] <= W.
    """
    INF = W + 1  # any weight above W is as good as unreachable
    dp = [INF] * (V + 1)
    dp[0] = 0
    vlim = 0
    for w, v in items:
        vlim += v
        if vlim > V:
            vlim = V
        dp[v:vlim + 1] = [a if a <= b + w else b + w
                          for a, b in zip(dp[v:vlim + 1], dp)]
    for x in range(V, -1, -1):
        if dp[x] <= W:
            return x
    return 0


def mitm(items, W):
    """Meet in the middle for n <= 30.

    Enumerate all subsets of each half (weight <= W only), sort the left
    half's pairs and prune dominated ones (keeping strictly increasing
    values), then for each right subset binary-search the best left partner
    that still fits.  The empty subset is always present on both sides, so
    the exact-fit pair is never missed.
    """
    h = len(items) // 2
    left = items[:h]
    right = items[h:]

    L = [(0, 0)]
    for w, v in left:
        L += [(a + w, b + v) for a, b in L if a + w <= W]
    L.sort()
    lw = []
    lv = []
    best = -1
    for a, b in L:
        if b > best:
            best = b
            lw.append(a)
            lv.append(b)

    R = [(0, 0)]
    for w, v in right:
        R += [(a + w, b + v) for a, b in R if a + w <= W]
    ans = 0
    for a, b in R:
        i = bisect_right(lw, W - a) - 1
        if i >= 0:
            tot = b + lv[i]
            if tot > ans:
                ans = tot
    return ans


def frontier(items, W):
    """Pareto-frontier method (slow; safety net only).

    Keeps the sorted list of (weight, value) pairs no other pair beats:
    weights strictly increasing, values strictly increasing, one pair per
    weight (the best value for that weight).  Used only if a case met none
    of the four bounds, which the bounty guarantees never happens.

    The merge is linear, not a re-sort per item: `pairs` is sorted by
    weight, and `new` is sorted too (adding a constant weight preserves
    order), so the two lists merge in one pass.  Equal weights are
    collapsed to the max value while merging -- a lower value at the same
    weight is dominated, so dropping it cannot change the answer -- which
    bounds the frontier at W+1 pairs (one per distinct weight) instead of
    letting it grow without bound.  The prune in the same pass keeps only
    strictly increasing values, exactly as before.
    """
    pairs = [(0, 0)]
    for w, v in items:
        new = [(a + w, b + v) for a, b in pairs if a + w <= W]
        i = j = 0
        ni = len(pairs)
        nj = len(new)
        pruned = []
        best = -1
        while i < ni or j < nj:
            if j >= nj or (i < ni and pairs[i][0] < new[j][0]):
                a, b = pairs[i]
                i += 1
            elif i >= ni or new[j][0] < pairs[i][0]:
                a, b = new[j]
                j += 1
            else:  # same weight: keep the max value
                a = pairs[i][0]
                b = pairs[i][1] if pairs[i][1] >= new[j][1] else new[j][1]
                i += 1
                j += 1
            if b > best:
                best = b
                pruned.append((a, b))
        pairs = pruned
    return pairs[-1][1] if pairs else 0


def solve_case(items, W, tw, tv):
    """Pick the cheapest exact method for one case.

    items holds only usable items (weight <= W, value > 0); tw/tv are their
    total weight/value; n is their count.
    """
    n = len(items)
    if n == 0:
        return 0
    if tw <= W:
        return tv
    cap_ok = n * W <= _LIMIT
    val_ok = n * tv <= _LIMIT
    if n <= 30:
        mitm_cost = 8 * (1 << (n // 2))
        cap_cost = n * W if cap_ok else _INF
        val_cost = n * tv if val_ok else _INF
        if mitm_cost <= cap_cost and mitm_cost <= val_cost:
            return mitm(items, W)
        if cap_cost <= val_cost:
            return cap_dp(items, W)
        return val_dp(items, W, tv)
    if cap_ok and val_ok:
        if n * W <= n * tv:
            return cap_dp(items, W)
        return val_dp(items, W, tv)
    if cap_ok:
        return cap_dp(items, W)
    if val_ok:
        return val_dp(items, W, tv)
    return frontier(items, W)


def main():
    names = os.listdir('/input')
    name = None
    for nm in names:
        if nm.endswith('.in'):
            name = nm
            break
    if name is None:
        name = names[0]
    with open('/input/' + name, 'rb') as f:
        data = f.read()
    a = list(map(int, data.split()))
    p = 0
    t = a[0] if a else 0
    p = 1
    out = []
    append = out.append
    for _ in range(t):
        n_in = a[p]
        W = a[p + 1]
        p += 2
        blk = a[p:p + 2 * n_in]
        p += 2 * n_in
        items = [(w, v) for w, v in zip(blk[0::2], blk[1::2])
                 if w <= W and v]
        tw = sum(w for w, _ in items)
        tv = sum(v for _, v in items)
        append(str(solve_case(items, W, tw, tv)))
    oname = name[:-3] + '.out' if name.endswith('.in') else name + '.out'
    with open('/output/' + oname, 'wb') as f:
        f.write(('\n'.join(out) + '\n').encode())


if __name__ == '__main__':
    main()
