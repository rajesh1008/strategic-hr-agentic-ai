"""Capability-based design: capabilities, one accountable owner, benches (synthetic)."""
import math

def p_uncovered(holders, absence):
    """Chance that no holder is present on a day, holders absent independently."""
    return absence ** holders

def uncovered_days(holders, absence, days=250):
    return days * p_uncovered(holders, absence)

def poisson_cdf(k, mu):
    return sum(math.exp(-mu) * mu ** i / math.factorial(i) for i in range(k + 1))

def pipeline_cover(seats, turnover, ready):
    """Chance that `ready` opted-in successors cover a year's vacancies in `seats` (Poisson)."""
    mu = seats * turnover
    return {"expected_vacancies": round(mu, 2), "p_covered": round(poisson_cdf(ready, mu), 3)}

def ready_needed(seats, turnover, target=0.9):
    k = 0
    while poisson_cdf(k, seats * turnover) < target:
        k += 1
    return k

def check_capabilities(caps, canvas_tasks, skills_ids, absence, bench_risk=0.02):
    """CAP-1 to CAP-6 for each capability; returns {cap id: {check: finding}}."""
    res = {}
    for c in caps:
        f = {}
        owners = c.get("accountable", [])
        f["CAP-1"] = "" if len(owners) == 1 else ("no accountable owner" if not owners else "accountable owners: " + " and ".join(owners))
        off = [t for t in c.get("tasks", []) if t not in canvas_tasks]
        f["CAP-2"] = "no tasks" if not c.get("tasks") else ("task not on a signed canvas: " + ", ".join(off) if off else "")
        f["CAP-3"] = "" if c.get("skills") and all(s in skills_ids for s in c["skills"]) else "skill not in the skills graph"
        humans = [h for h in c.get("holders", []) if not h.startswith("agent:")]
        f["CAP-4"] = "" if humans else "held only by an agent identity"
        thin = sorted(site for site, n in c.get("bench", {}).items() if p_uncovered(n, absence) > bench_risk)
        f["CAP-5"] = "" if not thin else "bench too thin at " + ", ".join(thin)
        if c.get("critical"):
            need = ready_needed(c["seats"], c["turnover"])
            f["CAP-6"] = "" if c.get("ready", 0) >= need else f"{c.get('ready', 0)} ready, {need} needed for 90% cover"
        res[c["id"]] = f
    return res
