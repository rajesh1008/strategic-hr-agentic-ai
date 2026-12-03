"""Chapter 29 companion, R33 extension: market percentiles, incentives, statements,
calibration, EU pay-transparency reporting, executive LTI, benefits and pensions.
Deterministic code only. Synthetic examples; no model calls; not a legal or payroll engine."""
from __future__ import annotations
import re, statistics
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_HALF_UP

Q2 = D("0.01")
def money(x: D) -> D: return D(x).quantize(Q2, ROUND_HALF_UP)

# --- 1. Market percentiles, survey ageing and geographic differentials -------------
def interpolate(points: dict[int, D], pct: float) -> D:
    """Linear interpolation between reported survey percentiles. Never extrapolates."""
    ks = sorted(points)
    if not ks or pct < ks[0] or pct > ks[-1]:
        raise ValueError(f"P{pct} outside reported range P{ks[0] if ks else '-'}-P{ks[-1] if ks else '-'}")
    vals = [points[k] for k in ks]
    if any(b < a for a, b in zip(vals, vals[1:])):
        raise ValueError("survey percentiles are not monotonic")
    for lo, hi in zip(ks, ks[1:]):
        if lo <= pct <= hi:
            if hi == lo: return points[lo]
            return points[lo] + (points[hi] - points[lo]) * D(str((pct - lo) / (hi - lo)))
    return points[ks[0]]

def market_position(salary: D, points: dict[int, D]) -> str | float:
    """Inverse of interpolate: the percentile a salary sits at, or a band label outside the data."""
    ks = sorted(points)
    if salary < points[ks[0]]: return f"below P{ks[0]}"
    if salary > points[ks[-1]]: return f"above P{ks[-1]}"
    for lo, hi in zip(ks, ks[1:]):
        if points[lo] <= salary <= points[hi]:
            span = points[hi] - points[lo]
            return float(lo) if span == 0 else round(lo + float((salary - points[lo]) / span) * (hi - lo), 1)

def age_points(points: dict[int, D], annual_rate: D, months: int) -> dict[int, D]:
    """Age every percentile by the same movement assumption (a forecast, not an observation)."""
    f = (1 + annual_rate) ** (D(months) / 12)
    return {k: v * f for k, v in points.items()}

def geo_adjust(points: dict[int, D], factor: D, table_version: str) -> dict:
    """Apply a location differential from a versioned table; the version travels with the result."""
    if not (D("0.5") <= factor <= D("2.0")):
        raise ValueError("location factor outside plausible bounds; check the table")
    return {"points": {k: v * factor for k, v in points.items()}, "factor": factor, "table": table_version}

# --- 2. Incentive plan: funding, eligibility, proration, awards ---------------------
def metric_payout(actual: D, threshold: D, target: D, maximum: D,
                  at_threshold: D = D(50), at_max: D = D(200)) -> D:
    """Piecewise-linear payout percentage for one metric: 0 below threshold, capped at maximum."""
    if not threshold < target < maximum: raise ValueError("need threshold < target < maximum")
    if actual < threshold: return D(0)
    if actual >= maximum: return at_max
    if actual <= target:
        return at_threshold + (D(100) - at_threshold) * (actual - threshold) / (target - threshold)
    return D(100) + (at_max - D(100)) * (actual - target) / (maximum - target)

def pool_funding(metrics: list[dict], gate: dict | None = None) -> dict:
    """Weighted funding percentage. A gate (e.g. minimum operating profit) zeroes the pool."""
    if abs(sum(m["weight"] for m in metrics) - D(1)) > D("0.0001"): raise ValueError("weights must sum to 1")
    if gate and gate["actual"] < gate["minimum"]:
        return {"funding_pct": D(0), "gate_met": False, "lines": []}
    lines = [(m["name"], metric_payout(m["actual"], m["threshold"], m["target"], m["max"]), m["weight"]) for m in metrics]
    pct = sum(p * w for _, p, w in lines)
    return {"funding_pct": pct.quantize(Q2, ROUND_HALF_UP), "gate_met": True,
            "lines": [(n, p.quantize(Q2, ROUND_HALF_UP), w) for n, p, w in lines]}

GOOD_LEAVER = {"retirement", "death", "redundancy", "ill_health", "transfer_of_undertaking"}

def eligibility(e: dict, plan: dict) -> tuple[bool, str]:
    """Plan-document eligibility. Every 'no' carries its reason; reasons are plan rules, not law."""
    if e.get("plan") != plan["id"]: return False, "not a participant in this plan"
    if e["hire_date"] > plan["entry_cutoff"]: return False, f"hired after entry cut-off {plan['entry_cutoff']}"
    if e.get("leave_date") and e["leave_date"] < plan["pay_date"]:
        if e.get("leaver_reason") in GOOD_LEAVER: return True, f"good leaver ({e['leaver_reason']}): prorated"
        return False, "left before payment date and not a good leaver"
    if e.get("misconduct_finding"): return False, "forfeited under the plan's misconduct clause (named reviewer required)"
    return True, "eligible"

def prorated_target(segments: list[dict], year_start: date, year_end: date) -> D:
    """Target bonus over a plan year from effective-dated segments.
    Each segment: start, end (inclusive), salary, target_pct, fte, paid (False for unpaid leave)."""
    days_in_year = D((year_end - year_start).days + 1)
    total = D(0); cursor = None
    for s in sorted(segments, key=lambda s: s["start"]):
        a, b = max(s["start"], year_start), min(s["end"], year_end)
        if b < a: continue
        if cursor and a <= cursor: raise ValueError(f"overlapping segments at {a}")
        cursor = b
        if not s.get("paid", True): continue
        days = D((b - a).days + 1)
        total += s["salary"] * s["target_pct"] / 100 * s["fte"] * days / days_in_year
    return money(total)

MODIFIER = {5: D("1.50"), 4: D("1.20"), 3: D("1.00"), 2: D("0.50"), 1: D("0")}

def awards(people: list[dict], funding_pct: D, pool_cap: D | None = None, cap_mult: D = D("2.0")) -> dict:
    """Individual award = prorated target x funding x modifier, capped; then scaled to the pool if needed."""
    raw = {}
    for p in people:
        if p["rating"] not in MODIFIER: raise ValueError(f"{p['id']}: rating {p['rating']} not in plan")
        a = p["target"] * funding_pct / 100 * MODIFIER[p["rating"]]
        raw[p["id"]] = min(a, p["target"] * cap_mult)
    pool = sum(p["target"] for p in people) * funding_pct / 100
    if pool_cap is not None: pool = min(pool, pool_cap)
    total = sum(raw.values()); scale = D(1) if total <= pool or total == 0 else pool / total
    final = allocate_cents({k: v * scale for k, v in raw.items()}, money(pool) if scale < 1 else None)
    return {"pool": money(pool), "requested": money(total), "scale": scale.quantize(D("0.0001")), "awards": final,
            "paid": sum(final.values())}

def allocate_cents(amounts: dict[str, D], must_total: D | None) -> dict[str, D]:
    """Round to cents without overshooting: floor each amount, then hand out leftover cents by largest remainder."""
    from decimal import ROUND_FLOOR
    fl = {k: v.quantize(Q2, ROUND_FLOOR) for k, v in amounts.items()}
    if must_total is None: return {k: money(v) for k, v in amounts.items()}
    left = int((must_total - sum(fl.values())) / Q2)
    for k in sorted(amounts, key=lambda k: (-(amounts[k] - fl[k]), k))[:max(left, 0)]:
        fl[k] += Q2
    return fl

# --- 3. Personalised compensation statements ---------------------------------------
def statement(e: dict) -> dict:
    """Build the statement from approved, read-back records only; each figure names its source."""
    lines = [
        ("Base salary from 1 April", e["new_salary"], "payroll readback " + e["readback_id"]),
        ("Base salary increase", e["new_salary"] - e["old_salary"], "approved batch " + e["batch_id"]),
        ("Annual incentive (paid)", e["bonus"], "incentive register " + e["bonus_run"]),
        ("Employer pension contribution (plan year)", e["pension_er"], "pension provider file " + e["pension_file"]),
        ("Employer cost of benefits elected", e["benefits_er"], "benefits enrolment " + e["benefits_id"]),
    ]
    if e.get("lti_units"):
        lines.append(("LTI granted (units, unvested)", D(e["lti_units"]), "equity ledger " + e["grant_id"]))
    pct = ((e["new_salary"] - e["old_salary"]) / e["old_salary"] * 100).quantize(D("0.1"), ROUND_HALF_UP)
    cash = e["new_salary"] + e["bonus"] + e["pension_er"] + e["benefits_er"]
    return {"employee": e["id"], "currency": e["currency"], "lines": [(a, money(b), s) for a, b, s in lines],
            "increase_pct": pct, "total_cash_and_benefits": money(cash)}

FORBIDDEN = [r"\bguarantee", r"\bpromise", r"\bwill (?:always|definitely)", r"\bcompared (?:with|to) (?:your )?colleague", r"\bpeers? (?:earn|are paid)"]

def check_narrative(text: str, st: dict) -> list[str]:
    """A drafted cover note may only repeat numbers in the statement and may not promise or compare."""
    allowed = {str(v) for _, v, _ in st["lines"]} | {str(st["increase_pct"]), str(st["total_cash_and_benefits"])}
    allowed |= {f"{v:,}" for _, v, _ in st["lines"]} | {f"{st['total_cash_and_benefits']:,}"}
    allowed |= {s.split('.')[0] for s in list(allowed)}  # whole-unit renderings
    findings = []
    for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        if n.rstrip('.,') not in allowed and not re.fullmatch(r"20\d\d|[1-9]|1[0-2]|3[01]", n):
            findings.append(f"NUM: {n} not in statement")
    for pat in FORBIDDEN:
        if re.search(pat, text, re.I): findings.append(f"TONE: matches /{pat}/")
    return findings

# --- 4. Calibration analytics -----------------------------------------------------
def calibration(proposals: list[dict], min_n: int = 8, top: tuple = (4, 5), z_flag: float = 2.5) -> dict:
    """Flags for the calibration panel. Nothing is changed; flags are questions, not findings.
    A manager is flagged when the top-rating share differs from the organisation's by more than z_flag
    binomial standard errors; small teams are listed for individual review instead of being compared."""
    org_top = sum(p["rating"] in top for p in proposals) / len(proposals)
    by_mgr = {}
    for p in proposals: by_mgr.setdefault(p["manager"], []).append(p)
    flags = []
    for m, ps in sorted(by_mgr.items()):
        n = len(ps); share = sum(p["rating"] in top for p in ps) / n
        if n < min_n:
            flags.append({"manager": m, "n": n, "type": "SMALL_TEAM", "note": "too few to compare; review individually"})
        else:
            z = (share - org_top) / (org_top * (1 - org_top) / n) ** 0.5
            if abs(z) > z_flag:
                flags.append({"manager": m, "n": n, "type": "DISTRIBUTION", "top_share": round(share, 3), "z": round(z, 2)})
        off = [p["id"] for p in ps if not (p["guide_lo"] <= p["proposed_pct"] <= p["guide_hi"])]
        if off: flags.append({"manager": m, "type": "OFF_GUIDELINE", "ids": off})
    groups = {}
    for p in proposals: groups.setdefault(p["group"], []).append(p["rating"] in top)
    small = [g for g, v in groups.items() if len(v) < min_n]
    rates = {g: round(sum(v) / len(v), 3) for g, v in groups.items() if len(v) >= min_n}
    return {"org_top_share": round(org_top, 3), "flags": flags, "group_top_share": rates, "suppressed_groups": small}

# --- 5. EU Pay Transparency Directive (2023/970): Article 9 indicators, Article 10 trigger
def _gap(m: list[D], f: list[D], fn) -> D | None:
    if not m or not f: return None
    mm = D(str(fn(m)))
    return None if mm == 0 else ((mm - D(str(fn(f)))) / mm * 100).quantize(Q2, ROUND_HALF_UP)

def art9_indicators(workers: list[dict]) -> dict:
    """Points (a)-(g) of Art. 9(1). 'Pay level' is gross annual pay and the corresponding hourly pay (Art. 3);
    this function works on hourly figures. Category definitions are the employer's gender-neutral structure."""
    M = [w for w in workers if w["sex"] == "M"]; F = [w for w in workers if w["sex"] == "F"]
    h = lambda ws: [w["hourly_total"] for w in ws]
    v = lambda ws: [w["hourly_variable"] for w in ws if w["hourly_variable"] > 0]
    ranked = sorted(workers, key=lambda w: (w["hourly_total"], w["id"]))
    q = [ranked[i * len(ranked) // 4:(i + 1) * len(ranked) // 4] for i in range(4)]
    cats = {}
    for c in sorted({w["category"] for w in workers}):
        cm = [w for w in M if w["category"] == c]; cf = [w for w in F if w["category"] == c]
        cats[c] = {"n_m": len(cm), "n_f": len(cf),
                   "basic_gap": _gap([w["hourly_basic"] for w in cm], [w["hourly_basic"] for w in cf], statistics.mean),
                   "variable_gap": _gap([w["hourly_variable"] for w in cm], [w["hourly_variable"] for w in cf], statistics.mean),
                   "total_gap": _gap(h(cm), h(cf), statistics.mean)}
    return {"a_mean_gap": _gap(h(M), h(F), statistics.mean),
            "b_mean_variable_gap": _gap(v(M), v(F), statistics.mean),
            "c_median_gap": _gap(h(M), h(F), statistics.median),
            "d_median_variable_gap": _gap(v(M), v(F), statistics.median),
            "e_share_receiving_variable": {"F": round(len(v(F)) / len(F), 4), "M": round(len(v(M)) / len(M), 4)},
            "f_quartiles_female_share": [round(sum(w["sex"] == "F" for w in b) / len(b), 4) for b in q],
            "g_categories": cats}

def reporting_due(workers: int, year: int) -> str:
    """Art. 9(2)-(5) cadence as enacted in the Directive; national law may go further."""
    if workers >= 250: return "report" if year >= 2027 else "none"
    if workers >= 150: return "report" if year >= 2027 and (year - 2027) % 3 == 0 else "none"
    if workers >= 100: return "report" if year >= 2031 and (year - 2031) % 3 == 0 else "none"
    return "voluntary unless national law requires"

def add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12); y += d.year; m += 1
    last = [31, 29 if y % 4 == 0 and (y % 100 != 0 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(d.day, last))

def jpa_status(category: str, gap: D | None, justified: bool, remedied_on: date | None,
               submitted_on: date, today: date) -> str:
    """Art. 10(1): all three conditions -> joint pay assessment. Returns a state, not a decision."""
    if gap is None: return "NO_COMPARISON"      # one sex absent from the category
    if abs(gap) < 5: return "BELOW_THRESHOLD"
    if justified: return "JUSTIFIED_RECORDED"    # justification itself is agreed with workers' representatives
    deadline = add_months(submitted_on, 6)
    if remedied_on and remedied_on <= deadline: return "REMEDIED_IN_WINDOW"
    if today <= deadline: return f"REMEDY_WINDOW_OPEN_UNTIL_{deadline.isoformat()}"
    return "JOINT_PAY_ASSESSMENT_REQUIRED"

def suppress(cells: dict[str, dict], min_n: int = 5) -> dict:
    """Mark category cells where publication could reveal an identifiable worker's pay (Art. 12(3) option)."""
    return {c: ({**v, "restricted": True} if min(v["n_m"], v["n_f"]) < min_n else {**v, "restricted": False})
            for c, v in cells.items()}

# --- 6. Executive pay and long-term incentives -------------------------------------
def lti_units(target_value: D, price: D, mix: dict[str, D]) -> dict[str, int]:
    """Face-value grant sizing: units = value x mix / price, rounded down."""
    if abs(sum(mix.values()) - D(1)) > D("0.0001"): raise ValueError("mix must sum to 1")
    return {k: int(target_value * w / price) for k, w in mix.items()}

def vesting(units: int, grant: date, kind: str) -> list[tuple[date, int]]:
    """'ratable3': one third each anniversary, remainder in the last tranche; 'cliff3': all at year three."""
    if kind == "cliff3": return [(add_months(grant, 36), units)]
    if kind == "ratable3":
        a = units // 3
        return [(add_months(grant, 12), a), (add_months(grant, 24), a), (add_months(grant, 36), units - 2 * a)]
    raise ValueError(kind)

def percentile_rank(value: float, peers: list[float]) -> float:
    """Rank among peers plus the company, (r-1)/(n-1), as the plan document defines it."""
    allv = sorted(peers + [value]); n = len(allv)
    below = sum(x < value for x in allv); ties = sum(x == value for x in allv)
    return round((below + (ties - 1) / 2) / (n - 1) * 100, 2)

def rtsr_vesting(pr: float, abs_tsr_negative: bool) -> float:
    """Relative TSR schedule (plan policy): 0 below P25, 50% at P25, 100% at P50, 200% at P90+; capped at 100% if TSR < 0."""
    if pr < 25: v = 0.0
    elif pr < 50: v = 50 + (pr - 25) * 2
    elif pr < 90: v = 100 + (pr - 50) * 2.5
    else: v = 200.0
    return round(min(v, 100.0) if abs_tsr_negative else v, 2)

def burn_rate(granted: int, weighted_shares: int) -> D:
    return (D(granted) / D(weighted_shares) * 100).quantize(D("0.001"), ROUND_HALF_UP)

# --- 7. Benefits eligibility and pension administration ----------------------------
def benefit_eligibility(e: dict, rule: dict, as_of: date) -> dict:
    """Effective-dated plan rule: class, hours, waiting period, entry date. Output is a determination with reasons."""
    reasons = []
    if e["class"] not in rule["classes"]: reasons.append(f"class {e['class']} not covered")
    if e["weekly_hours"] < rule["min_hours"]: reasons.append(f"hours {e['weekly_hours']} < {rule['min_hours']}")
    entry = e["hire_date"] + timedelta(days=rule["waiting_days"])
    if rule.get("entry") == "first_of_month_after" and entry.day != 1:
        entry = add_months(entry.replace(day=1), 1)
    if as_of < entry: reasons.append(f"waiting period ends; entry {entry.isoformat()}")
    return {"eligible": not reasons, "entry_date": entry.isoformat(), "reasons": reasons, "rule": rule["version"]}

def life_event_window(event_date: date, notified: date, days: int) -> bool:
    return event_date <= notified <= event_date + timedelta(days=days)

# UK automatic enrolment, 2026/27 (gov.uk review published Dec 2025): annual figures.
UK_AE = {"trigger": D(10000), "lel": D(6240), "uel": D(50270)}
def uk_ae(age: int, spa: int, annual_pay: D, t: dict = UK_AE) -> dict:
    qe = max(D(0), min(annual_pay, t["uel"]) - t["lel"])
    if 22 <= age < spa and annual_pay > t["trigger"]: cat = "eligible jobholder: auto-enrol"
    elif 16 <= age < 75 and annual_pay > t["lel"]: cat = "non-eligible jobholder: may opt in"
    elif 16 <= age < 75: cat = "entitled worker: may join"
    else: cat = "outside duties"
    return {"category": cat, "qualifying_earnings": qe}

# US 401(k), 2027 limits from IRS Notice 2026-66: 402(g) 25,500; 401(a)(17) 375,000; 415(c) 75,000.
US_2027 = {"402g": D(25500), "401a17": D(375000), "415c": D(75000)}
def k401(pay_periods: list[D], deferral_pct: D, match: list[tuple[D, D]], limits: dict = US_2027) -> dict:
    """Per-period deferral and match with the 402(g) stop and 401(a)(17) pay cap; annual true-up of the match.
    match: tiers of (pct of pay, match rate), e.g. [(3, 1.0), (2, 0.5)] -- a plan design, not a legal requirement."""
    ytd_pay = ytd_def = ytd_match = D(0)
    def m_for(pay, dfr):
        out = D(0); rem = dfr / pay * 100 if pay else D(0)
        for band, rate in match:
            take = min(rem, band); out += pay * take / 100 * rate; rem -= take
            if rem <= 0: break
        return out
    for p in pay_periods:
        capped = max(D(0), min(p, limits["401a17"] - ytd_pay)); ytd_pay += p
        d = min(capped * deferral_pct / 100, limits["402g"] - ytd_def); d = max(d, D(0))
        ytd_def += d; ytd_match += m_for(capped, d)
    elig_pay = min(sum(pay_periods), limits["401a17"])
    true_match = m_for(elig_pay, ytd_def)
    total = ytd_def + true_match
    return {"deferral": money(ytd_def), "match_paid": money(ytd_match), "true_up": money(true_match - ytd_match),
            "within_415c": total <= limits["415c"]}

def reconcile_provider(expected: dict[str, D], provider: dict[str, D], tol: D = D("0.01")) -> dict:
    """Payroll deductions versus the pension provider's receipt file. Any difference blocks the remittance sign-off."""
    missing = sorted(set(expected) - set(provider)); extra = sorted(set(provider) - set(expected))
    diff = sorted(k for k in set(expected) & set(provider) if abs(expected[k] - provider[k]) > tol)
    return {"missing": missing, "unexpected": extra, "mismatch": diff, "sign_off_allowed": not (missing or extra or diff)}
