"""Run the synthetic 2028 cycle fixture end to end (seeded, no model calls)."""
import random, statistics, json
from decimal import Decimal as D, ROUND_HALF_UP
import numpy as np
from comp_cycle import *

R = random.Random(2028)
COUNTRIES = {"US": ("USD", 4200, D("0.035")), "UK": ("GBP", 1900, D("0.032")),
             "DE": ("EUR", 1100, D("0.030")), "IN": ("INR", 2400, D("0.085")),
             "SG": ("SGD", 400, D("0.035"))}
assert sum(v[1] for v in COUNTRIES.values()) == 10000
GRADE_MID = {"US": 98000, "UK": 61000, "DE": 72000, "IN": 1850000, "SG": 105000}
PROG = 0.12  # midpoint progression per grade
SPREAD = D("0.50")
pop = []
for c, (cur, n, _) in COUNTRIES.items():
    for i in range(n):
        g = R.choices([7, 8, 9, 10, 11], [20, 30, 25, 15, 10])[0]
        mid = D(str(GRADE_MID[c] * (1 + PROG) ** (g - 9)))
        lo, _, hi = structure(mid, SPREAD)
        gender = R.choice("FM")
        cr = R.gauss(0.99 if gender == "M" else 0.97, 0.09)
        sal = (mid * D(str(cr))).quantize(D(1), ROUND_HALF_UP)
        sal = min(max(sal, lo.quantize(D(1))), (hi * D("1.04")).quantize(D(1)))
        hire_m = R.randint(0, 150)
        rating = R.choices([1, 2, 3, 4, 5], [2, 8, 55, 27, 8])[0]
        pop.append({"id": f"{c}{i:05d}", "country": c, "job": f"J{R.randint(1,40):02d}", "grade": g,
                    "loc": c, "salary": sal, "mid": mid, "min": lo, "max": hi, "cr": sal / mid,
                    "rating": rating, "gender": gender, "tenure": hire_m / 12,
                    "prorate": D(1) if hire_m >= 12 else D(max(hire_m, 0)) / 12})
out = {}
# 1 market pricing worked example
pts = [{"vendor": "Survey A", "match": "exact", "orgs": 14, "p50": D(112000), "months": 12, "rate": D("0.034")},
       {"vendor": "Survey B", "match": "close", "orgs": 9, "p50": D(118500), "months": 9, "rate": D("0.034")},
       {"vendor": "Survey C", "match": "partial", "orgs": 4, "p50": D(97000), "months": 15, "rate": D("0.034")}]
for p in pts: p["aged"] = age(p["p50"], p["rate"], p["months"])
ref = blend(pts)
lo, mid, hi = structure(ref, SPREAD)
out["pricing"] = {"aged": [str(p["aged"].quantize(D("0.01"))) for p in pts], "market_ref": str(ref.quantize(D("0.01"))),
                  "range": [str(x.quantize(D("0.01"))) for x in (lo, mid, hi)],
                  "cr_104000": str(compa(D(104000), mid).quantize(D("0.0001"))),
                  "pen_104000": str(penetration(D(104000), lo, hi).quantize(D("0.0001")))}
# 2 merit allocation per country
alloc = {}
for c, (cur, n, rate) in COUNTRIES.items():
    sub = [e for e in pop if e["country"] == c]
    payroll = sum(e["salary"] for e in sub)
    budget = (payroll * rate).quantize(D(1))
    naive_k = budget / sum(e["salary"] * guideline(e["rating"], e["cr"]) * e["prorate"] for e in sub)
    k = solve_scale(sub, budget)
    spent = sum(increase(e, k)[0] for e in sub)
    lump = sum(increase(e, k)[1] for e in sub)
    capped = sum(1 for e in sub if increase(e, k)[1] > 0)
    naive_spend = sum(increase(e, naive_k)[0] for e in sub)
    for e in sub:
        b, l = increase(e, k); e["inc"] = b.quantize(D(1), ROUND_HALF_UP); e["lump"] = l.quantize(D(1), ROUND_HALF_UP)
    alloc[c] = {"currency": cur, "headcount": len(sub), "payroll": str(payroll), "budget": str(budget),
                "naive_k": str(naive_k.quantize(D("0.0001"))), "naive_spend_pct_of_budget": str((naive_spend / budget * 100).quantize(D("0.01"))),
                "k": str(k.quantize(D("0.0001"))), "spent": str(spent.quantize(D(1))), "lump_sum": str(lump.quantize(D(1))),
                "capped": capped, "zero_increase": sum(1 for e in sub if e["inc"] == 0)}
out["allocation"] = alloc
# 3 compression
hires = []
for e in pop:
    if e["tenure"] < 1:
        hires.append(e)
comp = compression([e for e in pop if e["tenure"] >= 2], hires)
comp5 = compression([e for e in pop if e["tenure"] >= 2], hires, tolerance=D("0.05"))
out["compression"] = {"new_hires": len(hires), "tenured": sum(1 for e in pop if e["tenure"] >= 2), "flagged": len(comp), "flagged_5pct": len(comp5),
                      "by_country": {c: sum(1 for x in comp if x["id"].startswith(c)) for c in COUNTRIES},
                      "by_country_5pct": {c: sum(1 for x in comp5 if x["id"].startswith(c)) for c in COUNTRIES},
                      "cost_to_hire_median_US": str(sum(x["gap"] for x in comp if x["id"].startswith("US")).quantize(D(1)))}
# 4 equity screen: adjusted log-pay coefficient for women before/after, per country
eq = {}
for c in COUNTRIES:
    sub = [e for e in pop if e["country"] == c]
    X = np.array([[1, e["gender"] == "F", e["grade"], float(e["tenure"]), e["rating"]] for e in sub], float)
    for label, key in (("before", lambda e: e["salary"]), ("after", lambda e: e["salary"] + e["inc"])):
        y = np.log([float(key(e)) for e in sub])
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        eq.setdefault(c, {})[label] = round(float(np.expm1(beta[1]) * 100), 3)
out["equity_adjusted_female_pct"] = eq
# 5 reconciliation with seeded faults
approved = [{"id": e["id"], "new": e["salary"] + e["inc"]} for e in pop if e["inc"] > 0 and e["country"] == "US"]
readback = [dict(r) for r in approved]
readback.pop(17)                                    # one record not written
readback.append(dict(readback[40]))                 # one record written twice
readback[99]["new"] = D(str(readback[99]["new"]))[::-1] if False else readback[99]["new"] + 90  # mis-keyed value
readback.append({"id": "XX99999", "new": D(50000)}) # record not in the approved batch
out["reconcile"] = reconcile(approved, readback)
out["reconcile_clean"] = reconcile(approved, [dict(r) for r in approved])["release"]
# 6 India worked example (monthly, INR)
comps = {"basic": D(18000), "da": D(0), "hra": D(9000), "special": D(14000), "conveyance": D(1600), "employer_pf": D(2160)}
kinds = {"basic": "wage", "da": "wage", "hra": "excl", "special": "excl", "conveyance": "excl", "employer_pf": "other"}
w = code_wages(comps, kinds)
out["india"] = {"wages": str(w), "epf": {k: str(v) for k, v in epf(w).items()},
                "epf_old_ceiling": {k: str(v) for k, v in epf(w, D(15000)).items()},
                "gratuity_7y8m": str(gratuity(w, 7, 8)), "gratuity_basic_only_7y8m": str(gratuity(D(18000), 7, 8))}
# 7 survey submission validation with seeded defects
extract = [{"id": e["id"], "job": e["job"], "country": e["country"], "base": e["salary"], "as_of": "2028-04-01"} for e in pop]
mapping = {f"J{j:02d}": {"code": f"SV-{1000+j}", "status": "approved"} for j in range(1, 41)}
mapping["J07"]["status"] = "proposed"          # agent proposal not yet approved
del mapping["J33"]                              # job with no survey match
extract[5]["base"] = D(0)                       # zero pay from a terminated record
extract[6]["as_of"] = "2028-03-01"              # stale snapshot row
extract.append(dict(extract[8]))                # duplicated employee
extract[11]["base"] = extract[11]["base"] * 12  # monthly value annualised twice
out["submission"] = validate_submission(extract, mapping, "2028-04-01", len(pop))
json.dump(out, open("cycle_output.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
