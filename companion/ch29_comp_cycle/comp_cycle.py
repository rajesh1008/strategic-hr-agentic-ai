"""Hartwell annual compensation cycle engine (synthetic fixture, R32 companion code).

Deterministic services calculate; the job-matching agent only proposes matches with
quoted evidence; people approve; a separately authorised dispatcher writes approved
records. Nothing in this module calls a model or writes to any system.
All data are synthetic. Survey values are fixture values, not vendor data.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal as D, ROUND_HALF_UP
import random, statistics, math, hashlib, json

# ---------- market pricing ----------
MATCH_WEIGHT = {"exact": D("1.0"), "close": D("0.7"), "partial": D("0.4")}

def age(value: D, annual_rate: D, months: int) -> D:
    """Age a survey value to the cycle effective date: v * (1+r)^(m/12)."""
    if months < 0:
        raise ValueError("survey effective date after cycle date")
    return value * D(str(math.pow(1 + float(annual_rate), months / 12)))

def blend(points: list[dict], min_orgs: int = 5) -> D:
    """Weighted market reference from aged survey points.
    weight = match weight x min(1, orgs/10); points below min_orgs are excluded."""
    used = [p for p in points if p["orgs"] >= min_orgs and p["match"] in MATCH_WEIGHT]
    if not used:
        raise ValueError("no usable survey point")
    w = [MATCH_WEIGHT[p["match"]] * min(D(1), D(p["orgs"]) / 10) for p in used]
    return sum(wi * p["aged"] for wi, p in zip(w, used)) / sum(w)

def structure(mid: D, spread: D) -> tuple[D, D, D]:
    """Range with midpoint centred: min = 2*mid/(2+s), max = min*(1+s)."""
    lo = 2 * mid / (2 + spread)
    return lo, mid, lo * (1 + spread)

def compa(salary: D, mid: D) -> D:
    return salary / mid

def penetration(salary: D, lo: D, hi: D) -> D:
    return (salary - lo) / (hi - lo)

# ---------- merit ----------
# guideline percentages by rating (1-5) and compa-ratio band; illustrative policy
BANDS = [D("0.90"), D("1.00"), D("1.10")]
MATRIX = {5: [D("6.0"), D("5.0"), D("4.0"), D("3.0")],
          4: [D("4.5"), D("4.0"), D("3.0"), D("2.0")],
          3: [D("3.5"), D("3.0"), D("2.0"), D("1.0")],
          2: [D("1.5"), D("1.0"), D("0"), D("0")],
          1: [D("0"), D("0"), D("0"), D("0")]}

def band(cr: D) -> int:
    return sum(cr >= b for b in BANDS)

def guideline(rating: int, cr: D) -> D:
    if rating not in MATRIX:
        raise ValueError(f"rating {rating!r} not in matrix")
    return MATRIX[rating][band(cr)] / 100

def increase(e: dict, k: D) -> tuple[D, D]:
    """Return (base increase, lump sum) for scale k; capped at range max."""
    raw = e["salary"] * guideline(e["rating"], e["cr"]) * k * e["prorate"]
    room = max(D(0), e["max"] - e["salary"])
    base = min(raw, room)
    return base, raw - base

def solve_scale(pop: list[dict], budget: D, tol: D = D("0.5")) -> D:
    """Bisection for k so that sum of capped base increases meets the budget.
    Caps make spend piecewise linear in k, so a closed form k = B / sum(s*m) is wrong."""
    def spend(k):
        return sum(increase(e, k)[0] for e in pop)
    lo, hi = D(0), D(1)
    while spend(hi) < budget:
        hi *= 2
        if hi > 64:
            raise ValueError("budget unreachable under caps")
    for _ in range(200):
        mid = (lo + hi) / 2
        if spend(mid) < budget: lo = mid
        else: hi = mid
        if abs(spend(hi) - budget) <= tol: break
    return hi

# ---------- compression ----------
def compression(pop: list[dict], hires: list[dict], min_tenure: float = 2.0,
                tolerance: D = D(0)) -> list[dict]:
    out = []
    cells = {}
    for h in hires:
        cells.setdefault((h["job"], h["grade"], h["loc"]), []).append(h["salary"])
    for e in pop:
        c = cells.get((e["job"], e["grade"], e["loc"]))
        if c and len(c) >= 3 and e["tenure"] >= min_tenure:
            ref = D(str(statistics.median(c)))
            if e["salary"] < ref * (1 - tolerance):
                out.append({"id": e["id"], "gap": ref - e["salary"]})
    return out

# ---------- India lane ----------
def code_wages(components: dict[str, D], kinds: dict[str, str]) -> D:
    """Code on Wages s.2(y) one-half rule, simplified: wages = components of kind 'wage';
    if components of kind 'excl' (the clauses that count toward the proviso) exceed
    one-half of (wage + excl), the excess is added to wages. 'other' items are ignored."""
    wage = sum(v for k, v in components.items() if kinds[k] == "wage")
    excl = sum(v for k, v in components.items() if kinds[k] == "excl")
    total = wage + excl
    excess = max(D(0), excl - total / 2)
    return wage + excess

def epf(wage: D, ceiling: D = D(25000), voluntary_full: bool = False) -> dict:
    base = wage if voluntary_full else min(wage, ceiling)
    ee = (base * D("0.12")).quantize(D(1), ROUND_HALF_UP)
    eps = (min(wage, ceiling) * D("0.0833")).quantize(D(1), ROUND_HALF_UP)
    er_epf = (base * D("0.12")).quantize(D(1), ROUND_HALF_UP) - eps
    return {"base": base, "employee": ee, "employer_eps": eps, "employer_epf": er_epf}

def gratuity(monthly_wage: D, years: int, months: int, ceiling: D = D(2000000)) -> D:
    yrs = years + (1 if months > 6 else 0)
    return min((monthly_wage * 15 / 26 * yrs).quantize(D(1), ROUND_HALF_UP), ceiling)

# ---------- reconciliation ----------
def reconcile(approved: list[dict], readback: list[dict]) -> dict:
    a = {r["id"]: r["new"] for r in approved}
    seen = {}
    dup = []
    for r in readback:
        if r["id"] in seen: dup.append(r["id"])
        seen[r["id"]] = r["new"]
    missing = sorted(set(a) - set(seen))
    extra = sorted(set(seen) - set(a))
    diff = sorted(i for i in set(a) & set(seen) if a[i] != seen[i])
    return {"approved": len(a), "readback_rows": len(readback), "missing": missing,
            "unexpected": extra, "duplicates": sorted(set(dup)), "value_mismatch": diff,
            "approved_total": str(sum(a.values())), "readback_total": str(sum(r["new"] for r in readback)),
            "release": not (missing or extra or dup or diff)}

# ---------- survey submission validation ----------
def validate_submission(rows: list[dict], mapping: dict[str, dict], as_of: str,
                        hris_count: int) -> dict:
    """Checks an HRIS extract before it is sent to a survey vendor.
    mapping: internal job code -> {"code": vendor code, "status": "approved"|"proposed"}.
    Findings are held for an analyst; the function never drops or edits a row."""
    f = {"unmapped": [], "unapproved_match": [], "bad_pay": [], "wrong_as_of": [],
         "duplicate_id": [], "outlier": []}
    seen = set()
    by_code = {}
    for r in rows:
        if r["id"] in seen: f["duplicate_id"].append(r["id"])
        seen.add(r["id"])
        m = mapping.get(r["job"])
        if m is None: f["unmapped"].append(r["id"]); continue
        if m["status"] != "approved": f["unapproved_match"].append(r["id"])
        if not isinstance(r["base"], D) or r["base"] <= 0: f["bad_pay"].append(r["id"]); continue
        if r["as_of"] != as_of: f["wrong_as_of"].append(r["id"])
        by_code.setdefault((m["code"], r["country"]), []).append(r)
    for (code, c), rs in by_code.items():
        if len(rs) < 5: continue
        logs = [math.log(float(r["base"])) for r in rs]
        mu, sd = statistics.mean(logs), statistics.pstdev(logs)
        f["outlier"] += [r["id"] for r, l in zip(rs, logs) if sd and abs(l - mu) / sd > 3]
    counts = {k: len(v) for k, v in f.items()}
    blocking = ("unmapped", "unapproved_match", "bad_pay", "wrong_as_of", "duplicate_id")
    return {"rows": len(rows), "hris_in_scope": hris_count, "count_match": len(rows) == hris_count,
            "findings": counts, "examples": {k: v[:3] for k, v in f.items() if v},
            "submit": len(rows) == hris_count and not any(f[k] for k in blocking)}
