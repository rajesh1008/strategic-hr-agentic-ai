"""Non-response checks and raking weights (deterministic).

The weights use only aggregate counts from the HR system (how many
people work in each site x worker type and grade band). No survey
response is linked to an employee record to build them.
"""
from __future__ import annotations
from collections import Counter
import numpy as np


def response_rates(workforce: list[dict], responses: list[dict], keys: tuple[str, ...]) -> dict:
    pop = Counter(tuple(w[k] for k in keys) for w in workforce)
    got = Counter(tuple(r[k] for k in keys) for r in responses)
    return {c: {"pop": pop[c], "resp": got.get(c, 0), "rate": round(got.get(c, 0) / pop[c], 3)} for c in sorted(pop)}


def rake(responses: list[dict], margins: dict[tuple[str, ...], Counter], iters: int = 100,
         tol: float = 1e-8, cap: float = 5.0) -> np.ndarray:
    """Iterative proportional fitting to population margins, with a weight cap.

    ``margins`` maps a tuple of field names to a Counter of population
    counts for each combination. The cap stops a handful of respondents
    in a poorly covered cell from carrying the result; capping trades a
    little bias for a lot of variance and is reported, not hidden.
    """
    n = len(responses)
    total = sum(next(iter(margins.values())).values())
    w = np.full(n, total / n)
    for _ in range(iters):
        before = w.copy()
        for keys, target in margins.items():
            cell = [tuple(r[k] for k in keys) for r in responses]
            sums = Counter()
            for c, wi in zip(cell, w):
                sums[c] += wi
            w = np.array([wi * target[c] / sums[c] if sums[c] else wi for c, wi in zip(cell, w)])
        mean_w = total / n
        w = np.minimum(w, cap * mean_w)
        if np.max(np.abs(w - before)) < tol:
            break
    return w


def kish_deff(w: np.ndarray) -> float:
    """Design effect from unequal weights: 1 + CV^2."""
    return float(1 + (w.std() / w.mean()) ** 2)


def effective_n(w: np.ndarray) -> float:
    return float(w.sum() ** 2 / (w ** 2).sum())


def weighted_mean(x: np.ndarray, w: np.ndarray) -> float:
    return float((x * w).sum() / w.sum())


def early_late(responses: list[dict], score) -> dict:
    """Continuum-of-resistance check: do late responders look different?"""
    e = [score(r) for r in responses if r["early"]]
    l = [score(r) for r in responses if not r["early"]]
    return {"early_n": len(e), "late_n": len(l), "early_mean": round(float(np.mean(e)), 3),
            "late_mean": round(float(np.mean(l)), 3)}


def sensitivity(resp_mean: float, response_rate: float, deltas=(0.0, 0.1, 0.2, 0.3, 0.5)) -> list[dict]:
    """If non-respondents differ by delta, what is the workforce mean?

    A statement of what would have to be true, not an estimate: the
    survey cannot tell us delta. The listening owner chooses a plausible
    range with the representatives and the report states it.
    """
    return [{"delta": d, "implied_mean": round(response_rate * resp_mean + (1 - response_rate) * (resp_mean + d), 3)}
            for d in deltas]
