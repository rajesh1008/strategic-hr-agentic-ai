"""Difference-in-differences on team-level aggregates (deterministic).

Input rows are team x quarter aggregates: team mean of the demands
score, respondent count, adoption cohort. No individual data enter.
Effects estimated on the synthetic panel are SYNTHETIC: they show the
method recovering an effect we planted, not a benefit anyone measured.
"""
from __future__ import annotations
from collections import defaultdict
import numpy as np

ADOPT = {"A": 3, "B": 5, "never": None}


def _ols_cluster(X: np.ndarray, y: np.ndarray, cl: np.ndarray, w: np.ndarray | None = None):
    """OLS (optionally weighted) with CR1 cluster-robust covariance."""
    if w is None:
        w = np.ones(len(y))
    sw = np.sqrt(w)
    Xw, yw = X * sw[:, None], y * sw
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    b = XtX_inv @ Xw.T @ yw
    u = yw - Xw @ b
    meat = np.zeros((X.shape[1], X.shape[1]))
    groups = np.unique(cl)
    for g in groups:
        idx = cl == g
        s = Xw[idx].T @ u[idx]
        meat += np.outer(s, s)
    G, n, k = len(groups), len(y), np.linalg.matrix_rank(Xw)
    V = G / (G - 1) * (n - 1) / (n - k) * XtX_inv @ meat @ XtX_inv
    return b, V


def _fe_design(rows, extra_cols):
    teams = sorted({r["team"] for r in rows}); qs = sorted({r["q"] for r in rows})
    ti = {t: i for i, t in enumerate(teams)}; qi = {q: i for i, q in enumerate(qs)}
    X = np.zeros((len(rows), len(extra_cols) + len(teams) + len(qs) - 1))
    for r_i, r in enumerate(rows):
        for c_i, f in enumerate(extra_cols):
            X[r_i, c_i] = f(r)
        X[r_i, len(extra_cols) + ti[r["team"]]] = 1
        if qi[r["q"]] > 0:
            X[r_i, len(extra_cols) + len(teams) + qi[r["q"]] - 1] = 1
    return X


def twfe(rows: list[dict]) -> dict:
    """Static two-way fixed effects: y ~ D + team FE + quarter FE."""
    D = lambda r: float(ADOPT[r["cohort"]] is not None and r["q"] >= ADOPT[r["cohort"]])
    X = _fe_design(rows, [D])
    y = np.array([r["y"] for r in rows]); cl = np.array([r["team"] for r in rows])
    b, V = _ols_cluster(X, y, cl, np.array([r["n"] for r in rows], float))
    return {"estimate": round(float(b[0]), 3), "se": round(float(np.sqrt(V[0, 0])), 3)}


def event_study(rows: list[dict], leads: int = 3, lags: int = 3) -> dict:
    """Relative-time dummies (base = one quarter before adoption).

    Leads (k < -1) test parallel pre-trends; a joint Wald test on them is
    reported. Endpoints are binned. Never-treated teams anchor the
    quarter effects.
    """
    ks = [k for k in range(-leads, lags + 1) if k != -1]
    def rel(r):
        a = ADOPT[r["cohort"]]
        return None if a is None else max(-leads, min(lags, r["q"] - a))
    cols = [(lambda kk: (lambda r: float(rel(r) == kk)))(k) for k in ks]
    X = _fe_design(rows, cols)
    y = np.array([r["y"] for r in rows]); cl = np.array([r["team"] for r in rows])
    b, V = _ols_cluster(X, y, cl, np.array([r["n"] for r in rows], float))
    coef = {k: (round(float(b[i]), 3), round(float(np.sqrt(V[i, i])), 3)) for i, k in enumerate(ks)}
    lead_idx = [i for i, k in enumerate(ks) if k < -1]
    bl = b[lead_idx]; Vl = V[np.ix_(lead_idx, lead_idx)]
    wald = float(bl @ np.linalg.pinv(Vl) @ bl)
    from scipy.stats import chi2
    p = float(1 - chi2.cdf(wald, len(lead_idx)))
    return {"coef": coef, "pretrend_wald": round(wald, 2), "pretrend_df": len(lead_idx), "pretrend_p": round(p, 4)}


def group_time_att(rows: list[dict]) -> dict:
    """ATT(g,t) against never-treated teams, base period g-1, as in the
    group-time approach to staggered adoption. Simple averages of team
    means; respondent-count weights would be a defensible alternative and
    should be pre-registered either way.
    """
    by = defaultdict(dict)
    for r in rows:
        by[r["team"]][r["q"]] = r["y"]
    coh = {r["team"]: r["cohort"] for r in rows}
    never = [t for t in by if coh[t] == "never"]
    out = {}
    for g in ("A", "B"):
        a = ADOPT[g]; treated = [t for t in by if coh[t] == g]
        for t in sorted({r["q"] for r in rows}):
            if t < a:
                continue
            dt = np.mean([by[x][t] - by[x][a - 1] for x in treated])
            dc = np.mean([by[x][t] - by[x][a - 1] for x in never])
            out[(g, t)] = round(float(dt - dc), 3)
    return out


def placebo(rows: list[dict], fake_q: int = 2) -> dict:
    """Pretend cohort A adopted at ``fake_q`` and use only pre-adoption
    quarters. A clearly non-zero 'effect' is a warning about trends."""
    pre = [dict(r) for r in rows if r["q"] < ADOPT["A"] and r["cohort"] in ("A", "never")]
    D = lambda r: float(r["cohort"] == "A" and r["q"] >= fake_q)
    X = _fe_design(pre, [D])
    y = np.array([r["y"] for r in pre]); cl = np.array([r["team"] for r in pre])
    b, V = _ols_cluster(X, y, cl, np.array([r["n"] for r in pre], float))
    return {"placebo": round(float(b[0]), 3), "se": round(float(np.sqrt(V[0, 0])), 3)}


def verdict(es: dict, pl: dict, alpha: float = 0.05) -> str:
    """Release rule: no effect statement if the design checks fail."""
    if es["pretrend_p"] < alpha or abs(pl["placebo"]) > 2 * pl["se"]:
        return "NOT INTERPRETABLE: pre-trends or placebo fail; report design failure, not an effect"
    return "INTERPRETABLE UNDER STATED ASSUMPTIONS"
