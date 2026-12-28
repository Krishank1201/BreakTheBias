"""Non-parametric and clustered bootstrap statistical helpers with assumption guards."""

from __future__ import annotations

import math
import random
from typing import Any


def wilcoxon_signed_rank(diffs: list[float]) -> dict[str, Any]:
    """Paired Wilcoxon signed-rank test (normal approx with tie correction; guards small n)."""
    nonzero = [d for d in diffs if d != 0.0 and math.isfinite(d)]
    n = len(nonzero)
    if n < 6:
        return {
            "status": "INSUFFICIENT_DATA",
            "reason": f"Non-zero paired differences n={n} < 6; normal approximation inappropriate.",
            "n_nonzero": n,
            "n_zero_ties": sum(1 for d in diffs if d == 0.0),
            "p_value": None,
        }

    abs_sorted = sorted((abs(d), i) for i, d in enumerate(nonzero))
    ranks = [0.0] * n
    tie_correction = 0.0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs_sorted[j + 1][0] == abs_sorted[i][0]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[abs_sorted[k][1]] = avg_rank
        t = j - i + 1
        if t > 1:
            tie_correction += (t**3 - t) / 48.0
        i = j + 1

    w_pos = sum(ranks[idx] for idx, d in enumerate(nonzero) if d > 0)
    w_neg = sum(ranks[idx] for idx, d in enumerate(nonzero) if d < 0)
    w_stat = min(w_pos, w_neg)
    mean_w = n * (n + 1) / 4.0
    var_w = (n * (n + 1) * (2 * n + 1) / 24.0) - tie_correction
    if var_w <= 0:
        return {"status": "INSUFFICIENT_DATA", "reason": "Zero variance after tie correction.", "p_value": None}

    z = (w_stat - mean_w) / math.sqrt(var_w)
    # Two-sided normal survival using erfc
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return {
        "status": "COMPUTED_NORMAL_APPROX",
        "n_nonzero": n,
        "n_zero_ties": sum(1 for d in diffs if d == 0.0),
        "w_statistic": round(w_stat, 4),
        "z_score": round(z, 6),
        "p_value": round(min(1.0, max(0.0, p_val)), 6),
    }


def mcnemar_exact(b: int, c: int) -> dict[str, Any]:
    """Exact two-sided McNemar test on discordant paired counts (b, c)."""
    if b < 0 or c < 0:
        raise ValueError("Discordant counts must be non-negative.")
    n = b + c
    if n == 0:
        return {"status": "INSUFFICIENT_DATA", "reason": "Zero discordant pairs.", "b": b, "c": c, "p_value": None}
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5**n)
    p_val = min(1.0, 2.0 * tail)
    return {"status": "COMPUTED_EXACT", "b": b, "c": c, "n_discordant": n, "p_value": round(p_val, 6)}


def clustered_bootstrap_ci(
    clusters: dict[str, list[float]],
    *,
    n_resamples: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> dict[str, Any]:
    """Deterministic cluster-level bootstrap CI for the mean."""
    non_empty = {k: v for k, v in clusters.items() if v}
    if len(non_empty) < 2:
        return {
            "status": "INSUFFICIENT_DATA",
            "reason": f"Need >= 2 non-empty clusters; got {len(non_empty)}.",
            "ci_lower": None,
            "ci_upper": None,
        }
    keys = sorted(non_empty)
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        drawn: list[float] = []
        for _ in range(len(keys)):
            drawn.extend(non_empty[rng.choice(keys)])
        means.append(sum(drawn) / len(drawn))
    means.sort()
    lo_idx = max(0, int(math.floor((alpha / 2.0) * len(means))))
    hi_idx = min(len(means) - 1, int(math.ceil((1.0 - alpha / 2.0) * len(means))) - 1)
    obs_all = [x for k in keys for x in non_empty[k]]
    return {
        "status": "COMPUTED_BOOTSTRAP",
        "n_clusters": len(keys),
        "n_resamples": n_resamples,
        "alpha": alpha,
        "point_estimate": round(sum(obs_all) / len(obs_all), 6),
        "ci_lower": round(means[lo_idx], 6),
        "ci_upper": round(means[hi_idx], 6),
    }


def holm_bonferroni(p_values: list[float | None], *, alpha: float = 0.05) -> list[dict[str, Any]]:
    """Step-down Holm–Bonferroni multiple-comparison adjustment preserving None entries."""
    indexed = [(idx, p) for idx, p in enumerate(p_values) if p is not None]
    m = len(indexed)
    results: list[dict[str, Any]] = [
        {"index": i, "raw_p": p_values[i], "adjusted_p": None, "reject_null": False}
        for i in range(len(p_values))
    ]
    if m == 0:
        return results

    indexed.sort(key=lambda item: item[1])
    running_max = 0.0
    stopped = False
    for rank, (orig_idx, raw_p) in enumerate(indexed):
        adj = min(1.0, (m - rank) * raw_p)
        running_max = max(running_max, adj)
        reject = (not stopped) and (raw_p <= alpha / (m - rank))
        if not reject:
            stopped = True
        results[orig_idx] = {
            "index": orig_idx,
            "raw_p": raw_p,
            "adjusted_p": round(running_max, 6),
            "reject_null": reject,
        }
    return results
