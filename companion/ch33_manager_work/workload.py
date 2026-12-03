"""Manager workload: the week as a capacity model (synthetic assumptions)."""
import math
import numpy as np

def lognormal_mean(median, sigma):
    return median * math.exp(sigma ** 2 / 2)

def approval_hours(reports, f):
    """Expected weekly hours deciding agent proposals for one manager."""
    lam = reports * f["proposals_per_report"]
    t_flag = lognormal_mean(f["flag_minutes_median"], f["flag_minutes_sigma"]) / 60
    t_clean = f["clean_seconds"] / 3600
    return lam * (f["p_flag"] * t_flag + (1 - f["p_flag"]) * t_clean)

def week(reports, f, approvals="v2"):
    """Hours by component for a manager with `reports` direct reports."""
    appr = approval_hours(reports, f) if approvals == "v2" else reports * f["proposals_per_report"] * 3 / 3600
    parts = {
        "fixed": f["fixed_hours"],
        "people": reports * f["per_report_hours"],
        "approvals": appr,
        "hand-offs": reports * f["handoff_hours_per_report"],
        "checking": f["check_hours"],
        "coaching new starters": f["coaching_new_hours"],
    }
    parts["total"] = sum(parts.values())
    return parts

def max_span(f, hours=None, approvals="v2"):
    """Largest whole span whose week fits the hours available."""
    hours = hours or f["week_hours"]
    s = 0
    while week(s + 1, f, approvals)["total"] <= hours + 1e-9:
        s += 1
    return s

def span_change(managers_before, managers_after, reports_before):
    """Average span after a delayering that keeps the same number of reports."""
    staff = managers_before * reports_before
    return staff / managers_after

def budget_check(reports, f):
    """JR-3 in hours: is the approval budget at least the expected approval time?"""
    need = approval_hours(reports, f)
    return {"need_h": round(need, 2), "budget_h": round(f["approval_budget_hours"], 2),
            "ok": need <= f["approval_budget_hours"]}

def window_wait(per_day, windows, day_hours, t_flag_min, t_clean_min, p_flag, flagged_first=True,
                sims=20000, seed=20261201):
    """Time from proposal to decision when a manager decides in fixed windows.

    Arrivals are uniform over the working day (a Poisson day); the queue is cleared
    at each window, flagged proposals first if flagged_first. Returns mean and 95th
    percentile minutes for flagged proposals, the mean queue length at a window
    (L), and Little's law check L = lambda * W for the waiting part.
    """
    rng = np.random.default_rng(seed)
    gaps = day_hours / windows
    waits = []; lengths = []
    for _ in range(sims // 100):
        n = rng.poisson(per_day)
        t = rng.uniform(0, day_hours, n)
        flag = rng.random(n) < p_flag
        svc = np.where(flag, rng.lognormal(math.log(t_flag_min), 0.5, n), t_clean_min)
        nxt = (np.floor(t / gaps) + 1) * gaps                 # next window opens
        for w in np.unique(nxt):
            idx = np.where(nxt == w)[0]
            lengths.append(len(idx))
            order = sorted(idx, key=lambda i: (not flag[i], t[i])) if flagged_first else sorted(idx, key=lambda i: t[i])
            clock = 0.0
            for i in order:
                clock += svc[i]
                if flag[i]:
                    waits.append((w - t[i]) * 60 + clock)
    waits = np.array(waits)
    return {"mean_min": round(float(waits.mean()), 1), "p95_min": round(float(np.percentile(waits, 95)), 1),
            "mean_batch": round(float(np.mean(lengths)), 2)}

def little(lam_per_hour, wait_hours):
    """Little's law L = lambda W (average number waiting)."""
    return lam_per_hour * wait_hours
