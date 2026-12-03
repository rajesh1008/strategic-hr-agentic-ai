"""Markov transition model for workforce supply (aggregate counts only)."""
import numpy as np
from wfp_data import STATES, EXITS, FLOWS


def estimate_P(flows=FLOWS, states=STATES, exits=EXITS):
    """Maximum-likelihood quarterly transition matrix: counts / row totals.
    Rows: transient states; columns: transient states then exits."""
    cols = states + exits
    P = np.array([[flows[s].get(c, 0) for c in cols] for s in states], dtype=float)
    n = P.sum(axis=1, keepdims=True)
    if (n == 0).any():
        raise ValueError("a state has no observed person-quarters")
    return P / n, n.ravel()


def project(stock, P, quarters, hires=None):
    """Expected stock after each quarter: s_{t+1} = s_t Q + h_t (Q = transient block)."""
    k = len(STATES); Q = P[:, :k]
    s = np.array(stock, dtype=float); out = [s.copy()]; exits = np.zeros(P.shape[1] - k)
    for t in range(quarters):
        exits += s @ P[:, k:]
        s = s @ Q + (np.zeros(k) if hires is None else np.asarray(hires[t], float))
        out.append(s.copy())
    return np.array(out), exits


def expected_quarters_remaining(P):
    """Fundamental matrix N = (I - Q)^-1; row sums = expected quarters before exit."""
    k = len(STATES); Q = P[:, :k]
    N = np.linalg.inv(np.eye(k) - Q)
    return N, N.sum(axis=1)


def posterior_draws(flows=FLOWS, n=2000, rng=None, prior=0.5):
    """Dirichlet(counts + prior) draws for each row: uncertainty in P from small counts."""
    rng = rng or np.random.default_rng(0)
    cols = STATES + EXITS
    draws = np.empty((n, len(STATES), len(cols)))
    for i, s in enumerate(STATES):
        a = np.array([flows[s].get(c, 0) for c in cols], float) + prior
        draws[:, i, :] = rng.dirichlet(a, size=n)
    return draws
