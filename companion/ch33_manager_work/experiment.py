"""Testing the next card: stepped-wedge design, power and analysis (synthetic)."""
import math
import numpy as np

def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

Z975 = 1.959963984540054
Z80 = 0.8416212335729143

def sw_schedule(clusters, steps, base_periods=1):
    """0/1 matrix clusters x periods: equal groups cross over one step at a time."""
    T = steps + base_periods
    X = np.zeros((clusters, T), dtype=int)
    per = clusters // steps
    if per * steps != clusters:
        raise ValueError("clusters must divide evenly into steps")
    for g in range(steps):
        X[g * per:(g + 1) * per, base_periods + g:] = 1
    return X

def parallel_schedule(clusters, periods):
    X = np.zeros((clusters, periods), dtype=int); X[: clusters // 2, :] = 1
    return X

def gls_var(X, sigma2, tau2):
    """Variance of the treatment effect under period fixed effects and a random cluster effect.

    sigma2: variance of a cluster-period mean; tau2: between-cluster variance.
    """
    I, T = X.shape
    V = sigma2 * np.eye(T) + tau2 * np.ones((T, T)); Vi = np.linalg.inv(V)
    M = np.zeros((T + 1, T + 1))
    for i in range(I):
        Z = np.column_stack([np.eye(T), X[i]])
        M += Z.T @ Vi @ Z
    return float(np.linalg.inv(M)[-1, -1])

def hh_var(X, sigma2, tau2):
    """Hussey and Hughes (2007) closed form, for checking gls_var."""
    I, T = X.shape
    U = X.sum(); W = (X.sum(0) ** 2).sum(); V = (X.sum(1) ** 2).sum()
    return I * sigma2 * (sigma2 + T * tau2) / ((I * U - W) * sigma2 + (U ** 2 + I * T * U - T * W - I * V) * tau2)

def power(effect, var, z=Z975):
    return phi(abs(effect) / math.sqrt(var) - z)

def mde(var):
    return (Z975 + Z80) * math.sqrt(var)

def exposure(X):
    """Periods since crossing over (0 in the first treated period, -1 before)."""
    return np.where(X == 1, np.cumsum(X, axis=1) - 1, -1)

def effect_matrix(X, effect, ramp=None):
    """Effect in each cell: constant, or by exposure period if a ramp is given."""
    if ramp is None:
        return effect * X
    e = exposure(X)
    return np.where(e >= 0, np.array(ramp)[np.clip(e, 0, len(ramp) - 1)], 0.0)

def simulate(X, base, effect, tau, m, trend=0.0, seed=20261201, ramp=None):
    """Cluster-period shares of flagged proposals approved despite a failed check."""
    rng = np.random.default_rng(seed)
    I, T = X.shape
    u = rng.normal(0, tau, I)[:, None]
    p = np.clip(base + u + trend * np.arange(T)[None, :] + effect_matrix(X, effect, ramp), 0.001, 0.999)
    return rng.binomial(m, p) / m

def twfe(Y, X):
    """Two-way fixed effects estimate with a cluster-robust (CR1) standard error."""
    I, T = Y.shape
    rows = []
    for i in range(I):
        for t in range(T):
            r = np.zeros(I + T); r[i] = 1
            if t: r[I + t - 1] = 1
            rows.append(np.r_[r[: I + T - 1], X[i, t]])
    A = np.array(rows); y = Y.reshape(-1)
    AtA_inv = np.linalg.pinv(A.T @ A); beta = AtA_inv @ A.T @ y; e = y - A @ beta
    meat = np.zeros((A.shape[1], A.shape[1]))
    for i in range(I):
        s = slice(i * T, (i + 1) * T); g = A[s].T @ e[s]; meat += np.outer(g, g)
    n, k = A.shape; adj = I / (I - 1) * (n - 1) / (n - k)
    V = adj * AtA_inv @ meat @ AtA_inv
    return float(beta[-1]), float(math.sqrt(V[-1, -1]))

def pre_post(Y, X):
    """Naive before-after: mean of treated cells minus mean of untreated cells."""
    return float(Y[X == 1].mean() - Y[X == 0].mean())

def monte_carlo(X, base, effect, tau, m, trend=0.0, sims=400, seed=20261201, ramp=None):
    est = []; rej = 0; naive = []
    for s in range(sims):
        Y = simulate(X, base, effect, tau, m, trend, seed + s, ramp)
        b, se = twfe(Y, X); est.append(b); naive.append(pre_post(Y, X))
        rej += abs(b / se) > Z975
    return {"mean_est": float(np.mean(est)), "sd_est": float(np.std(est)), "reject": rej / sims,
            "naive_mean": float(np.mean(naive))}

def design_effect(m, icc):
    return 1 + (m - 1) * icc

def twfe_exposure(Y, X):
    """Exposure-time model: one effect per period since crossover; returns effects and their mean.

    The mean is taken over exposure periods with equal weight (a pre-registered estimand).
    """
    I, T = Y.shape
    e = exposure(X); L = int(e.max()) + 1
    rows = []
    for i in range(I):
        for t in range(T):
            r = np.zeros(I + T - 1 + L); r[i] = 1
            if t: r[I + t - 1] = 1
            if e[i, t] >= 0: r[I + T - 1 + e[i, t]] = 1
            rows.append(r)
    A = np.array(rows); y = Y.reshape(-1)
    beta = np.linalg.lstsq(A, y, rcond=None)[0]
    eff = beta[I + T - 1:]
    return [float(x) for x in eff], float(np.mean(eff))
