"""How long a change takes to reach every region, and the drift it leaves (synthetic)."""
import math
import random
import t34_data as D


def harmonic(n: int) -> float:
    return sum(1 / k for k in range(1, n + 1))


def expected_max_exp(n: int, mu: float) -> float:
    """E[max of n independent exponential lags with mean mu] = mu * H_n."""
    return mu * harmonic(n) if n > 0 else 0.0


def binom(n, k, q):
    return math.comb(n, k) * q ** k * (1 - q) ** (n - k)


def days_to_complete(model: str, n_regions: int, p=None) -> float:
    p = p or {}
    mc, mr, ml = (p.get("mu_central", D.MU_CENTRAL), p.get("mu_regional", D.MU_REGIONAL),
                  p.get("mu_local", D.MU_LOCAL_REVIEW))
    q = D.LOCAL_SHARE
    if model == "centralised":
        return mc
    if model == "federated":
        return expected_max_exp(n_regions, mr)
    # hybrid: one central release, held until every affected region's process owner has reviewed it
    return mc + sum(binom(n_regions, k, q) * expected_max_exp(k, ml) for k in range(n_regions + 1))


def drift_region_days(model: str, n_regions: int, p=None) -> float:
    """Region-days a region runs an older version after another region already has the fix."""
    if model != "federated":
        return 0.0
    mr = (p or {}).get("mu_regional", D.MU_REGIONAL)
    return (n_regions - 1) * mr            # sum of lags minus n times the expected minimum (mu / n)


def per_year(model: str, agents=None, p=None) -> dict:
    """Averages over a year of changes, each to an agent drawn uniformly from the register."""
    A = agents or D.AGENTS
    p = p or {}
    ns = [len(a["used"]) for a in A.values()]
    k = D.CHANGES_PER_YEAR
    days = sum(days_to_complete(model, n, p) for n in ns) / len(ns)
    drift = k * sum(drift_region_days(model, n, p) for n in ns) / len(ns)
    pm = p.get("p_miss", D.P_MISS)[model]
    misses = k * sum(n * D.LOCAL_SHARE for n in ns) / len(ns) * pm
    return {"days_to_complete": days, "drift_region_days": drift, "local_misses": misses}


def simulate_max(n: int, mu: float, trials: int = 20000, seed: int = D.SEED) -> float:
    rng = random.Random(seed)
    return sum(max(rng.expovariate(1 / mu) for _ in range(n)) for _ in range(trials)) / trials
