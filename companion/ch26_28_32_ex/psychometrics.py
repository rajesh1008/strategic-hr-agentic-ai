"""Reliability and item checks for a short survey scale (deterministic)."""
from __future__ import annotations
import numpy as np


def matrix(responses: list[dict], items: list[str], reverse: tuple[str, ...] = ()) -> np.ndarray:
    """Respondents x items, reverse-keyed items flipped on a 1-5 scale."""
    X = np.array([[r[i] for i in items] for r in responses], dtype=float)
    for j, it in enumerate(items):
        if it in reverse:
            X[:, j] = 6 - X[:, j]
    return X


def cronbach_alpha(X: np.ndarray) -> float:
    k = X.shape[1]
    item_var = X.var(axis=0, ddof=1).sum()
    total_var = X.sum(axis=1).var(ddof=1)
    return float(k / (k - 1) * (1 - item_var / total_var))


def corrected_item_total(X: np.ndarray) -> list[float]:
    """Correlation of each item with the sum of the OTHER items."""
    tot = X.sum(axis=1)
    return [float(np.corrcoef(X[:, j], tot - X[:, j])[0, 1]) for j in range(X.shape[1])]


def alpha_if_deleted(X: np.ndarray) -> list[float]:
    return [cronbach_alpha(np.delete(X, j, axis=1)) for j in range(X.shape[1])]


def one_factor_loadings(X: np.ndarray, iters: int = 200) -> np.ndarray:
    """Principal-axis factoring, one factor, on the correlation matrix."""
    R = np.corrcoef(X, rowvar=False)
    h2 = 1 - 1 / np.diag(np.linalg.inv(R))          # start: squared multiple correlations
    for _ in range(iters):
        Rr = R.copy(); np.fill_diagonal(Rr, h2)
        vals, vecs = np.linalg.eigh(Rr)
        lam = vecs[:, -1] * np.sqrt(max(vals[-1], 1e-9))
        new = np.clip(lam ** 2, 1e-4, 0.999)
        if np.max(np.abs(new - h2)) < 1e-6:
            break
        h2 = new
    return lam if lam.sum() >= 0 else -lam


def omega_total(X: np.ndarray) -> float:
    """McDonald's omega from standardised one-factor loadings."""
    lam = one_factor_loadings(X)
    return float(lam.sum() ** 2 / (lam.sum() ** 2 + (1 - lam ** 2).sum()))


def item_report(X: np.ndarray, items: list[str], min_r: float = 0.30) -> list[dict]:
    rit, aid, lam = corrected_item_total(X), alpha_if_deleted(X), one_factor_loadings(X)
    a = cronbach_alpha(X)
    out = []
    for j, it in enumerate(items):
        flag = []
        if rit[j] < min_r:
            flag.append("weak item-total")
        if aid[j] > a + 0.01:
            flag.append("alpha rises if dropped")
        out.append({"item": it, "r_it": round(rit[j], 3), "alpha_if_deleted": round(aid[j], 3),
                    "loading": round(float(lam[j]), 3), "flags": flag})
    return out


def loadings_by_group(responses: list[dict], items: list[str], key: str,
                      reverse: tuple[str, ...] = (), tol: float = 0.20, min_n: int = 60) -> dict:
    """Crude configural check: does any item load very differently in one group?

    This is a screening step before a proper multi-group factor analysis,
    not a substitute for it. A flagged item goes to the translators and
    the listening owner; scores are not compared across the groups until
    it is resolved.
    """
    groups = sorted({r[key] for r in responses})
    pooled = one_factor_loadings(matrix(responses, items, reverse))
    res = {}
    for g in groups:
        sub = [r for r in responses if r[key] == g]
        if len(sub) < min_n:
            res[g] = {"n": len(sub), "status": "too few to test"}
            continue
        lam = one_factor_loadings(matrix(sub, items, reverse))
        diffs = {it: round(float(lam[j] - pooled[j]), 3) for j, it in enumerate(items)}
        res[g] = {"n": len(sub), "alpha": round(cronbach_alpha(matrix(sub, items, reverse)), 3),
                  "flagged": [it for it, d in diffs.items() if abs(d) > tol], "diffs": diffs}
    return res
