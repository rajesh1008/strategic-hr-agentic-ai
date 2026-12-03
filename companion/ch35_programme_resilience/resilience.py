"""Recovery targets from harm clocks, availability, outage simulation and manual-route surge (synthetic)."""
import math, random
import t35_data as D
import t34_data as D34
from human_route import hourly_rate
from erlang import servers_for


def recovery_targets(svc: dict) -> dict:
    """The latest point to switch to the manual route still leaves time to finish it before harm."""
    switch_by = svc["mtd"] - svc["manual"]
    return {"rto_h": switch_by, "rpo_ok": svc["export_every"] <= svc["rpo"],
            "worst_loss_h": svc["export_every"], "feasible": switch_by > 0}


def serial(avails) -> float:
    return math.prod(avails)


def with_manual(a_auto: float, a_manual: float) -> float:
    """The service continues if either the automated path or the manual route works."""
    return 1 - (1 - a_auto) * (1 - a_manual)


def outage_sim(rate, median_min, sigma, rto_h, years=20000, seed=D.SEED) -> dict:
    rng = random.Random(seed)
    mu = math.log(median_min)
    beyond_years = 0
    beyond_hours = 0.0
    longest = []
    for _ in range(years):
        n, t = 0, rng.expovariate(rate)
        worst = 0.0
        while t < 1.0:
            n += 1
            h = math.exp(rng.gauss(mu, sigma)) / 60
            worst = max(worst, h)
            beyond_hours += max(0.0, h - rto_h)
            t += rng.expovariate(rate)
        longest.append(worst)
        beyond_years += worst > rto_h
    longest.sort()
    return {"p_year_beyond": beyond_years / years, "hours_beyond_per_year": beyond_hours / years,
            "p50_longest_h": longest[years // 2], "p90_longest_h": longest[int(years * 0.9)]}


def surge(utc_hour: int, containment: float = None) -> dict:
    """Extra people the human route needs in one hour if the agent stops and every enquiry comes to a person."""
    c = D34.CONTAINMENT if containment is None else containment
    t = D34.TARGET_WAIT_MIN / 60
    aht_h, aht_c = D34.AHT_GEN_MIN / 60, D.AHT_CONTAINED_MIN / 60
    lam_h = lam_c = 0.0
    for r in D34.REGIONS.values():
        local = (utc_hour + r["utc"]) % 24
        if D34.LOCAL_OPEN[0] <= local < D34.LOCAL_OPEN[1]:
            lam_h += hourly_rate(r, c)                       # hand-offs already reaching people
            lam_c += hourly_rate(r, 0.0) - hourly_rate(r, c)  # enquiries the agent would have closed
    lam = lam_h + lam_c
    aht = (lam_h * aht_h + lam_c * aht_c) / lam
    before = servers_for(lam_h, aht_h, t, D34.TARGET_SL)
    after = servers_for(lam, aht, t, D34.TARGET_SL)
    return {"arrivals_before": lam_h, "arrivals_after": lam, "aht_after_min": aht * 60,
            "advisers_before": before, "advisers_after": after, "extra": after - before}


def backlog(extra_load_per_h: float, spare_capacity_per_h: float, stop_h: float, clear_capacity_per_h: float) -> dict:
    """Fluid approximation: work arriving faster than it can be served piles up, then drains."""
    growth = max(0.0, extra_load_per_h - spare_capacity_per_h)
    peak = growth * stop_h
    clear = peak / clear_capacity_per_h if clear_capacity_per_h > 0 else math.inf
    return {"peak": peak, "hours_to_clear": clear}


CONTINGENCY_CHECKS = {
    "SC-1": ("switch to the manual route within the target", lambda t: t["switch_h"] <= t["target_switch_h"]),
    "SC-2": ("escrowed export restored and reconciled", lambda t: t["export_restored"] and t["export_rows_matched"] == t["export_rows_checked"]),
    "SC-3": ("candidate messages paused, not sent unchecked", lambda t: t["candidates_paused_messages"]),
    "SC-4": ("no decision made by anyone but a named person during the test", lambda t: t["decisions_made_during_test"] == 0),
    "SC-5": ("affected employees told how the service would run", lambda t: t["employees_told"]),
}


def contingency_result(test: dict, today: str) -> dict:
    res = {k: bool(f(test)) for k, (_, f) in CONTINGENCY_CHECKS.items()}
    y, m, d = map(int, test["date"].split("-"))
    ty, tm, td = map(int, today.split("-"))
    res["SC-6"] = (ty, tm, td) < (y + 1, m, d)    # the test is evidence for a year, like HO-5
    return res
