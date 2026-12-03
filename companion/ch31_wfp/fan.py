"""Deterministic scenario fan (companion re-implementation of the Chapter 31 glide)
and its Monte Carlo extension. Roles only: no function here accepts or returns a person."""
import math
import numpy as np
from wfp_data import ROLE_UNITS, READINGS, RAMP, QUARTERS, TASKS, REVIEW, WEIGHTS

# Role-level parameters (synthetic). The printed fan's own unit configuration and need()
# were not printed; these values reproduce its end counts (see run_wfp.py, check_fan).
ATTRITION = {"hr_admin": 0.15, "payroll_admin": 0.17, "site_admin": 0.10}   # a year
REDEPLOY_Q = {"hr_admin": 0.5, "payroll_admin": 1.0, "site_admin": 1.0}     # ring-fenced slots a quarter


def half_up(x):
    return int(math.floor(x + 0.5))


def need(n0, reading, q, growth=0.0):
    """Roles needed: today's roles x (1 - absorbed share x ramp) x volume growth."""
    return half_up(n0 * (1 - reading * RAMP[q]) * (1 + growth) ** ((q + 1) / 4))


def glide(case, readings=None, attrition=None, rng=None, growth=0.0, redeploy=None):
    """Leavers first, then ring-fenced redeployment, then risk at the end of the horizon.
    If rng is given, leavers are Binomial draws instead of the expected-value accumulator."""
    readings = readings or READINGS.get(case, READINGS["plan"])
    attrition = attrition or ATTRITION
    redeploy = REDEPLOY_Q if redeploy is None else redeploy
    tot = dict(end=0, leavers=0, redeployed=0, at_risk=0, hires=0, carried=0)
    by_role = {}
    path = np.zeros(len(QUARTERS))
    last = len(QUARTERS) - 1
    for role, n0 in ROLE_UNITS.items():
        staff, acc, slots = n0, 0.0, 0.0
        for q in range(len(QUARTERS)):
            n = need(n0, readings[role], q, growth)
            if rng is None:                       # printed glide: staff x attrition / 4
                acc += staff * attrition[role] / 4; go = int(acc); acc -= go
            else:                                 # constant hazard: 1-(1-a)^(1/4)
                go = int(rng.binomial(staff, 1 - (1 - attrition[role]) ** 0.25))
            staff -= go; tot["leavers"] += go
            slots += redeploy[role]
            surplus = staff - n; risk = 0
            if surplus > 0:
                move = min(surplus, int(slots)); slots -= move; staff -= move
                tot["redeployed"] += move; surplus -= move
            if surplus > 0 and q == last:
                risk = surplus
            elif surplus > 0:
                tot["carried"] += surplus
            elif surplus < 0:
                tot["hires"] += -surplus; staff = n
            staff -= risk; tot["at_risk"] += risk
            path[q] += staff
            by_role[role] = by_role.get(role, 0) + risk
        tot["end"] += staff
    tot["path"] = path.tolist()
    tot["at_risk_by_role"] = by_role
    return tot


def sample_readings(rng, common_shock_sd=0.15):
    """Draw absorbed shares. Each status gets a Beta around its weighted rate; a common
    multiplicative shock links roles (a slow programme is slow everywhere)."""
    shock = math.exp(rng.normal(0, common_shock_sd))
    out = {}
    # site_admin from its task rows: rate ~ Beta(mean=rate*weight, concentration by status)
    conc = {"Production": 200, "Shadow": 40, "Tested": 12, "Claimed": 4}
    s = 0.0
    for share, rate, status in TASKS["site_admin"]:
        m = rate * WEIGHTS[status]
        if m > 0:
            c = conc[status]; s += share * rng.beta(m * c, (1 - m) * c)
    out["site_admin"] = min(0.95, s * (1 - REVIEW) * shock)
    # hr and payroll: only aggregate readings printed; spread between base and high
    for role in ("hr_admin", "payroll_admin"):
        lo, mid, hi = (READINGS[k][role] for k in ("base", "plan", "high"))
        draw = rng.triangular(lo, mid, hi + (hi - mid))      # tail beyond high allowed
        out[role] = min(0.95, draw * shock)
    return out


def monte_carlo(n=10_000, seed=20261201, growth_sd=0.02, shock_sd=0.15):
    rng = np.random.default_rng(seed)
    ends, risks, carries, hires, paths, anyrisk = [], [], [], [], [], 0
    for _ in range(n):
        rd = sample_readings(rng, shock_sd)
        att = {k: float(np.clip(rng.normal(v, 0.02), 0.02, 0.30)) for k, v in ATTRITION.items()}
        g = rng.normal(0.0, growth_sd)
        r = glide("mc", readings=rd, attrition=att, rng=rng, growth=g)
        ends.append(r["end"]); risks.append(r["at_risk"]); carries.append(r["carried"])
        hires.append(r["hires"]); paths.append(r["path"]); anyrisk += r["at_risk"] > 0
    ends, risks, carries, hires, paths = map(np.array, (ends, risks, carries, hires, paths))
    p_any = anyrisk / n
    return {
        "n": n, "seed": seed,
        "end_p10_p50_p90": np.percentile(ends, [10, 50, 90]).tolist(),
        "risk_p50_p90_p95": np.percentile(risks, [50, 90, 95]).tolist(),
        "p_any_at_risk": p_any, "p_any_se": math.sqrt(p_any * (1 - p_any) / n),
        "carry_mean": float(carries.mean()), "hires_mean": float(hires.mean()),
        "path_bands": {k: np.percentile(paths, p, axis=0).round(1).tolist()
                       for k, p in (("p10", 10), ("p50", 50), ("p90", 90))},
        "risk_hist": np.bincount(risks.astype(int)).tolist(),
    }
