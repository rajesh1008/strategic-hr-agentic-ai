"""Driver-based demand, capacity and the headcount bridge (aggregate, synthetic)."""
from wfp_data import DRIVERS, HOURS_PER_FTE_Q, SHRINKAGE, READINGS, BRIDGE


def fte_needed(volume, hours_per_unit, absorbed=0.0, hours=HOURS_PER_FTE_Q, shrink=SHRINKAGE):
    """FTE = volume x handling hours x (1 - absorbed share) / (contracted hours x (1 - shrinkage))."""
    if not 0 <= shrink < 1:
        raise ValueError("shrinkage must be in [0, 1)")
    return volume * hours_per_unit * (1 - absorbed) / (hours * (1 - shrink))


def capacity_table(case="plan", growth=0.0):
    rows = []
    for role, (driver, vol, hpu) in DRIVERS.items():
        today = fte_needed(vol, hpu)
        after = fte_needed(vol * (1 + growth), hpu, READINGS[case][role])
        rows.append({"role": role, "driver": driver, "volume_q": vol, "hours_per_unit": hpu,
                     "fte_today": round(today, 1), "fte_after": round(after, 1),
                     "freed_fte": round(today - after, 1)})
    return rows


def volume_break_even(role, case="plan"):
    """Volume growth at which the absorbed work is fully used up: (1+g)(1-a) = 1."""
    a = READINGS[case][role]
    return 1 / (1 - a) - 1


def bridge(b=BRIDGE):
    """Reconcile HRIS heads to budget positions, payroll payees and FTE. Every difference
    must be explained by a named line; what is left is an exception for a person to clear."""
    ex = b["explained"]
    budget_gap = b["budget_positions"] - b["hris_heads"]
    payroll_gap = b["payroll_payees"] - b["hris_heads"]
    fte_gap = round(b["hris_heads"] - b["hris_fte"], 1)
    explained_budget = sum(v for k, v in ex.items() if k.startswith("budget"))
    explained_payroll = sum(v for k, v in ex.items() if k.startswith("payroll"))
    explained_fte = round(sum(v for k, v in ex.items() if k.startswith("fte")), 1)
    exceptions = []
    if budget_gap != explained_budget:
        exceptions.append(("budget", budget_gap - explained_budget))
    if payroll_gap != explained_payroll:
        exceptions.append(("payroll", payroll_gap - explained_payroll))
    if abs(fte_gap - explained_fte) > 0.05:
        exceptions.append(("fte", round(fte_gap - explained_fte, 1)))
    return {"budget_gap": budget_gap, "payroll_gap": payroll_gap, "fte_gap": fte_gap,
            "explained": ex, "exceptions": exceptions}
