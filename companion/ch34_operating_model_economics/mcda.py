"""Weighted comparison of the three designs, with uncertainty in weights and inputs (synthetic)."""
import math
import random
import t34_data as D
import economics as E
import latency as L
import ownership as O

CRITERIA = ("annual cost", "local-law misses", "days to complete a fix", "separation breaks", "drift region-days")
BASE_W = {"annual cost": 0.30, "local-law misses": 0.25, "days to complete a fix": 0.15,
          "separation breaks": 0.20, "drift region-days": 0.10}


def measures(model: str, containment=None, p=None) -> dict:
    """Five lower-is-better measures; annual cost includes the one-off spread over three years."""
    p = p or {}
    lat = L.per_year(model, p=p)
    run = E.run_cost(model, containment, p)["total"]
    oo = E.one_off(model, containment, p)["total"]
    return {"annual cost": run + oo / 3, "local-law misses": lat["local_misses"],
            "days to complete a fix": lat["days_to_complete"],
            "separation breaks": sum(O.separation_breaks(model).values()),
            "drift region-days": lat["drift_region_days"]}


def scores(ms: dict, w: dict) -> dict:
    """Value = (1 + best) / (1 + x) on each criterion, so the best option scores 1; then a weighted sum."""
    out = {m: 0.0 for m in ms}
    for c in CRITERIA:
        best = min(ms[m][c] for m in ms)
        scale = max(best, 1e-9) if c == "annual cost" else 1.0      # cost on a ratio scale, counts on (1+x)
        for m in ms:
            v = (scale + best) / (scale + ms[m][c]) if c != "annual cost" else best / ms[m][c]
            out[m] += w[c] * v
    return out


def dirichlet(rng, alpha: dict) -> dict:
    g = {k: rng.gammavariate(a, 1.0) for k, a in alpha.items()}
    s = sum(g.values())
    return {k: v / s for k, v in g.items()}


def draw_params(rng) -> tuple:
    ln = lambda: math.exp(rng.gauss(0, 0.25))
    p = {"aht_gen": D.AHT_GEN_MIN * ln(), "aht_spec": D.AHT_SPEC_MIN * ln(),
         "central_spec_factor": 1 + (D.CENTRAL_SPEC_FACTOR - 1) * ln(), "hyd_cost": D.HYD_COST * ln(),
         "cost_scale": ln(), "mu_central": D.MU_CENTRAL * ln(), "mu_regional": D.MU_REGIONAL * ln(),
         "mu_local": D.MU_LOCAL_REVIEW * ln(), "p_miss": {m: v * ln() for m, v in D.P_MISS.items()}}
    return rng.uniform(0.2, 0.6), p


MAX_MISSES = 1.0   # the forum's tolerance: expected local-law misses a year (a design choice, hypothetical)


def choose(ms: dict, w: dict, max_misses=None):
    """Weighted sum, optionally after screening out designs above the misses tolerance."""
    s = scores(ms, w)
    pool = [m for m in ms if max_misses is None or ms[m]["local-law misses"] <= max_misses]
    if not pool:
        return None, s
    return max(pool, key=s.get), s


def rank_probabilities(n: int = 400, concentration: float = 20.0, seed: int = D.SEED, max_misses=None) -> dict:
    rng = random.Random(seed)
    wins = {m: 0 for m in D.MODELS}
    wins[None] = 0
    eligible = {m: 0 for m in D.MODELS}
    for _ in range(n):
        w = dirichlet(rng, {k: concentration * v for k, v in BASE_W.items()})
        c, p = draw_params(rng)
        ms = {m: measures(m, c, p) for m in D.MODELS}
        for m in D.MODELS:
            eligible[m] += ms[m]["local-law misses"] <= MAX_MISSES
        best, _ = choose(ms, w, max_misses)
        wins[best] += 1
    return {"wins": {str(m): v / n for m, v in wins.items()}, "eligible": {m: v / n for m, v in eligible.items()}}


def miss_rate_threshold(model: str, max_misses: float = MAX_MISSES) -> float:
    """Largest per-pair miss probability at which a design stays within the tolerance."""
    per_unit = L.per_year(model, p={"p_miss": {m: 1.0 for m in D.MODELS}})["local_misses"]
    return max_misses / per_unit


def cost_weight_sweep(steps: int = 41) -> list:
    """Winner as the weight on annual cost runs from 0 to 1, other weights kept in proportion."""
    ms = {m: measures(m) for m in D.MODELS}
    rest = {k: v for k, v in BASE_W.items() if k != "annual cost"}
    tot = sum(rest.values())
    out = []
    for i in range(steps):
        wc = i / (steps - 1)
        w = {"annual cost": wc, **{k: (1 - wc) * v / tot for k, v in rest.items()}}
        s = scores(ms, w)
        out.append((wc, max(s, key=s.get), s))
    return out


def switch_points(sweep: list) -> list:
    return [(round(sweep[i][0], 3), sweep[i - 1][1], sweep[i][1]) for i in range(1, len(sweep)) if sweep[i][1] != sweep[i - 1][1]]
