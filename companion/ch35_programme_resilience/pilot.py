"""The DR-34-02 pilot as a programme item: sample sizes, duration, a pre-set decision rule and a dry run.

Nothing here is a pilot result. The dry run feeds simulated data through the analysis to test the code."""
import math, random
import t35_data as D
import t34_data as D34
import economics as E
import mcda as M
from release import binom_cdf

Z95 = 1.959964


def n_proportion(p: float, half_width: float, icc: float = 0.0, m: float = 1.0) -> int:
    """Contacts needed to estimate a share to +/- half_width at 95%, inflated for people with several contacts."""
    deff = 1 + (m - 1) * icc
    return math.ceil(Z95 ** 2 * p * (1 - p) / half_width ** 2 * deff)


def n_mean(cv: float, rel_half_width: float) -> int:
    """Timed cases needed to estimate a mean handling time to +/- rel_half_width of itself at 95%."""
    return math.ceil((Z95 * cv / rel_half_width) ** 2)


def cp_upper(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided Clopper-Pearson upper bound, by bisection on the exact binomial."""
    if k >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binom_cdf(k, n, mid) > 1 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def zero_miss_n(bound: float, conf: float = 0.95) -> int:
    return math.ceil(math.log(1 - conf) / math.log(1 - bound))


def power_show_below(n: int, true_p: float, bound: float, conf: float = 0.95) -> float:
    """Chance that the upper bound lands at or below `bound` when the true miss rate is true_p."""
    kmax = -1
    while cp_upper(kmax + 1, n, conf) <= bound:
        kmax += 1
    return binom_cdf(kmax, n, true_p)


def pairs_per_year(regions=("UK", "CEU")) -> float:
    """Live (change, region) pairs that touch a local step: far too few to measure a miss rate in a pilot."""
    return D34.CHANGES_PER_YEAR * len(regions) * D34.LOCAL_SHARE


def weekly_contacts(region: str, share: float = 1.0) -> float:
    r = D34.REGIONS[region]
    return r["staff"] * share * D34.CONTACTS_PER_EMPLOYEE / 50


def decide(c_lo: float, c_hi: float, miss_k: int, miss_n: int, threshold=None) -> dict:
    """Pre-set rule, written before any data: the move is judged on the whole confidence range."""
    thr = M.miss_rate_threshold("centralised") if threshold is None else threshold
    grid = [c_lo + i * (c_hi - c_lo) / 20 for i in range(21)]
    npvs = [E.npv("hybrid", containment=c)["npv"] for c in grid]
    if min(npvs) > 0:
        move = "start the hybrid move"
    elif max(npvs) < 0:
        move = "do not move; re-decide the design"
    else:
        move = "extend the pilot; the range straddles break-even"
    ub = cp_upper(miss_k, miss_n)
    central = "centralised eligible for the forum's screen" if ub <= thr else "centralised stays screened out"
    return {"move": move, "npv_min": min(npvs), "npv_max": max(npvs), "miss_upper": ub, "threshold": thr, "central": central}


def dry_run(seed: int = D.SEED, true_c: float = 0.45, true_miss: float = 0.03) -> dict:
    """Simulated inputs only: proves the analysis runs end to end and that its rule fires as written."""
    rng = random.Random(seed)
    n_c = n_proportion(0.4, 0.03, D.PILOT["design_effect_icc"], D.PILOT["contacts_per_person_in_window"])
    contained = sum(rng.random() < true_c for _ in range(n_c))
    p = contained / n_c
    half = Z95 * math.sqrt(p * (1 - p) / n_c)
    n_m = D.PILOT["history_pairs"] + D.PILOT["seeded_pairs"]
    misses = sum(rng.random() < true_miss for _ in range(n_m))
    return {"n_contacts": n_c, "containment": p, "ci": (p - half, p + half), "pairs": n_m, "misses": misses,
            **decide(p - half, p + half, misses, n_m)}


def decision_map(cs, ms, n_pairs: int, n_contacts: int) -> list:
    """For each (true containment, observed miss share), the decision the rule would give at the planned sizes."""
    out = []
    for m in ms:
        row = []
        k = round(m * n_pairs)
        for c in cs:
            half = Z95 * math.sqrt(c * (1 - c) / n_contacts)
            row.append(decide(c - half, c + half, k, n_pairs))
        out.append(row)
    return out
