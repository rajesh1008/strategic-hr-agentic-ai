"""The human route under three designs, hour by hour in UTC (synthetic assumptions)."""
import math
import t34_data as D
from erlang import servers_for


def hourly_rate(region: dict, containment: float) -> float:
    """Hand-offs per open hour for one region."""
    per_year = region["staff"] * D.CONTACTS_PER_EMPLOYEE * (1 - containment)
    hours = D.WORK_DAYS * (D.LOCAL_OPEN[1] - D.LOCAL_OPEN[0])
    return per_year / hours


def is_open(utc_hour: int, offset: float) -> bool:
    local = (utc_hour + offset) % 24
    return D.LOCAL_OPEN[0] <= local < D.LOCAL_OPEN[1]


def ist_night(utc_hour: int) -> bool:
    ist = (utc_hour + 5.5) % 24
    return not (7 <= ist < 21)


def pools(model: str, utc_hour: int, regions=None, containment=None, p=None):
    """Yield (pool name, arrivals per hour, mean handling hours, annual cost per FTE)."""
    R = regions or D.REGIONS
    c = D.CONTAINMENT if containment is None else containment
    p = p or {}
    aht_g = p.get("aht_gen", D.AHT_GEN_MIN) / 60
    aht_s = p.get("aht_spec", D.AHT_SPEC_MIN) / 60
    fac = p.get("central_spec_factor", D.CENTRAL_SPEC_FACTOR)
    hyd = p.get("hyd_cost", D.HYD_COST) * (1 + D.NIGHT_PREMIUM if ist_night(utc_hour) else 1)
    gen, spec = {}, {}
    for name, r in R.items():
        if is_open(utc_hour, r["utc"]):
            lam = hourly_rate(r, c)
            gen[name] = lam * (1 - r["spec"])
            spec[name] = lam * r["spec"]
    if model == "federated":
        for name in gen:
            lam = gen[name] + spec[name]
            aht = (gen[name] * aht_g + spec[name] * aht_s) / lam
            yield name, lam, aht, R[name]["cost"] * p.get("cost_scale", 1.0)
    elif model == "centralised":
        if gen:
            yield "HYD-gen", sum(gen.values()), aht_g, hyd
            yield "HYD-spec", sum(spec.values()), aht_s * fac, hyd
    elif model == "hybrid":
        if gen:
            yield "HYD-gen", sum(gen.values()), aht_g, hyd
        for name in spec:
            yield name + "-spec", spec[name], aht_s, R[name]["cost"] * p.get("cost_scale", 1.0)
    else:
        raise ValueError(model)


def staffing(model: str, regions=None, containment=None, p=None) -> dict:
    """Paid adviser FTE and annual cost of the human route for one design."""
    t = D.TARGET_WAIT_MIN / 60
    fte = cost = 0.0
    by_pool = {}
    for h in range(24):
        for name, lam, aht, unit in pools(model, h, regions, containment, p):
            n = servers_for(lam, aht, t, D.TARGET_SL)
            paid_h = n * D.WORK_DAYS / (1 - D.SHRINKAGE)
            fte += paid_h / D.FTE_HOURS
            cost += paid_h / D.FTE_HOURS * unit
            by_pool[name] = by_pool.get(name, 0) + paid_h / D.FTE_HOURS
    return {"fte": fte, "cost": cost, "by_pool": by_pool}
