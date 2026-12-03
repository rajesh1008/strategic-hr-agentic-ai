"""Operating-model economics: function cost, run cost by design, transition NPV (synthetic).

All money is US dollars at the book's planning rates. Every saving here is modelled from
assumptions; none is measured, and freed hours stay Claimed until records move them (Ch4).
"""
import t34_data as D
import human_route as HR
import ownership as O

QUAYFEN_SEAT = 29808          # Ch2: annual seat cost with overhead
QUAYFEN_SEATS = 370           # Ch34: seats on 31 March 2028
TIER0_COST = 2.10             # Ch2: modelled cost of one tier-0 conversation
PLATFORM_HR_SHARE = 900_000   # assumption: HR's share of Hartwell Gate and the agent platform a year
OVERSIGHT_H_MONTH = 262       # Ch34 sizing run, illustrative rates
COMPENSATING_H = 6.0          # assumption: outsider hours a month per broken separation rule
REGIONAL_VARIANT_COST = 15_000  # assumption: configuration and test upkeep a year per extra variant
GCC_HR_OPS = 260              # Ch2: HR operations staff at the Hyderabad centre


def function_cost(regions=None) -> dict:
    """Annual cost of the HR function as designed in April 2028, by component."""
    R = regions or D.REGIONS
    hr_people = sum(r["hr"] * r["cost"] for r in R.values())      # assumption: HR staff cost as the region's adviser rate
    gcc = GCC_HR_OPS * D.HYD_COST
    bpo = QUAYFEN_SEATS * QUAYFEN_SEAT
    contacts = sum(r["staff"] for r in R.values()) * D.CONTACTS_PER_EMPLOYEE
    tier0 = contacts * TIER0_COST
    oversight = OVERSIGHT_H_MONTH * 12 * D.OVERSIGHT_COST_PER_H
    parts = {"HR staff (340)": hr_people, "capability centre HR operations (260)": gcc,
             "outsourced tier 1 (370 seats)": bpo, "tier-0 agent conversations": tier0,
             "platform share": PLATFORM_HR_SHARE, "agent oversight": oversight}
    n = sum(r["staff"] for r in R.values())
    total = sum(parts.values())
    return {"parts": parts, "total": total, "employees": n, "per_employee": total / n,
            "ratio_employed": 100 * sum(r["hr"] for r in R.values()) / n,
            "ratio_with_gcc": 100 * (sum(r["hr"] for r in R.values()) + GCC_HR_OPS) / n,
            "ratio_with_bpo": 100 * (sum(r["hr"] for r in R.values()) + GCC_HR_OPS + QUAYFEN_SEATS) / n}


def per_employee_curve(fixed: float, variable: float, sizes) -> list:
    """Cost per employee = fixed / N + variable: the scale curve behind small-firm separation gaps."""
    return [(n, fixed / n + variable) for n in sizes]


def run_cost(model: str, containment=None, p=None, ownership_model=None) -> dict:
    """Annual run cost of the human route and the oversight layer for one design."""
    p = p or {}
    hr = HR.staffing(model, containment=containment, p=p)
    om = ownership_model or model
    hours = O.monthly_hours(om, p=p)["total"]
    rate = p.get("oversight_rate", D.OVERSIGHT_COST_PER_H)
    breaks = sum(O.separation_breaks(om).values())
    extra_variants = sum(len(v) for v in O.variants(om).values()) - len(D.AGENTS)
    parts = {"human route": hr["cost"], "oversight": hours * 12 * rate,
             "compensating controls": breaks * COMPENSATING_H * 12 * rate,
             "regional variants": extra_variants * REGIONAL_VARIANT_COST}
    return {"parts": parts, "total": sum(parts.values()), "fte": hr["fte"], "hr": hr}


def as_is(containment=None, p=None) -> dict:
    """April 2028: regional human route, central ownership under DR-34-01."""
    return run_cost("federated", containment, p, ownership_model="centralised")


TRANSITION = {   # assumptions; months are from the decision
    "centralised": dict(consult=3, dual=4, recruit=4000, spec_training=6000, redeploy=12000, setup=150_000),
    "hybrid":      dict(consult=3, dual=3, recruit=4000, spec_training=0, redeploy=12000, setup=120_000),
    "federated":   dict(consult=0, dual=0, recruit=0, spec_training=0, redeploy=0, setup=20_000 * 6 + 5_000 * 16),
}


def one_off(model: str, containment=None, p=None) -> dict:
    p = p or {}
    t = dict(TRANSITION[model]); t.update({k: v for k, v in p.items() if k in t})
    base = as_is(containment, p)
    new = run_cost(model, containment, p)
    base_pools = base["hr"]["by_pool"]
    if model == "federated":
        moved = 0.0; hires = 0.0
    elif model == "centralised":
        moved = sum(v for k, v in base_pools.items() if k != "IND")
        hires = max(0.0, new["hr"]["fte"] - base_pools.get("IND", 0))
    else:
        moved = sum(v * (1 - D.REGIONS[k]["spec"]) for k, v in base_pools.items() if k != "IND")
        hires = max(0.0, new["hr"]["by_pool"].get("HYD-gen", 0) - base_pools.get("IND", 0))
    hyd = p.get("hyd_cost", D.HYD_COST)
    ramp = hires * hyd * (14 / 52) * 0.5                          # Ch2: 14-week ramp; half a load assumed
    spec = (new["hr"]["by_pool"].get("HYD-spec", 0)) * t["spec_training"]
    dual = t["dual"] / 12 * new["parts"]["human route"]           # paying the new pools while the old still run
    parts = {"set-up": t["setup"], "recruitment": hires * t["recruit"], "ramp": ramp,
             "language and law training": spec, "redeployment and retraining": moved * t["redeploy"],
             "dual running": dual}
    return {"parts": parts, "total": sum(parts.values()), "moved_fte": moved, "hires": hires,
            "start_month": int(round(t["consult"] + t["dual"]))}


def npv(model: str, containment=None, p=None, months: int = 36) -> dict:
    p = p or {}
    r = p.get("discount", 0.08)
    base = as_is(containment, p)["total"]
    new = run_cost(model, containment, p)["total"]
    oo = one_off(model, containment, p)
    saving_m = (base - new) / 12
    pv = sum(saving_m / (1 + r) ** (m / 12) for m in range(oo["start_month"] + 1, months + 1))
    return {"annual_modelled_saving": base - new, "one_off": oo["total"], "pv_savings": pv,
            "npv": pv - oo["total"], "start_month": oo["start_month"]}


def npv_crossings(model: str, p=None, lo=0.0, hi=0.95, step=0.005) -> list:
    """Containment values (grid of 0.5 points) where the 36-month NPV changes sign."""
    grid = [lo + i * step for i in range(int(round((hi - lo) / step)) + 1)]
    vals = [npv(model, c, p)["npv"] for c in grid]
    return [round(grid[i], 3) for i in range(1, len(grid)) if (vals[i] > 0) != (vals[i - 1] > 0)]


def break_even_containment(model: str, p=None, lo=0.0, hi=0.95):
    """Lowest containment at which the design stops paying back in 36 months (None if it never does).
    Staffing is in whole advisers, so the curve is jagged and may cross zero more than once."""
    xs = npv_crossings(model, p, lo, hi)
    return xs[0] if xs else None


TORNADO = [("Hyderabad cost", "hyd_cost", D.HYD_COST), ("regional adviser cost", "cost_scale", 1.0),
           ("generalist handling time", "aht_gen", D.AHT_GEN_MIN), ("specialist handling time", "aht_spec", D.AHT_SPEC_MIN),
           ("dual-running months", "dual", None), ("redeployment cost per FTE", "redeploy", None),
           ("discount rate", "discount", 0.08), ("oversight hour cost", "oversight_rate", D.OVERSIGHT_COST_PER_H)]


def tornado(model: str, swing: float = 0.25) -> list:
    base = npv(model)["npv"]
    out = []
    for label, key, val in TORNADO:
        v0 = TRANSITION[model][key] if val is None else val
        if v0 == 0:
            out.append((label, 0.0, 0.0)); continue
        lo = npv(model, p={key: v0 * (1 - swing)})["npv"]
        hi = npv(model, p={key: v0 * (1 + swing)})["npv"]
        out.append((label, lo - base, hi - base))
    return sorted(out, key=lambda x: -max(abs(x[1]), abs(x[2])))
