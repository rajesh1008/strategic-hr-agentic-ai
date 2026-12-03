"""R33 worked examples on synthetic data (seed 2028). Every value here is synthetic or a plan-policy assumption."""
import json, random, statistics
from datetime import date
from decimal import Decimal as D
from cycle_ext import *

R = random.Random(2028); out = {}
# 1 percentiles
pts = {10: D(88000), 25: D(97500), 50: D(112000), 75: D(126000), 90: D(141000)}
aged = age_points(pts, D("0.034"), 12)
geo = geo_adjust(aged, D("1.08"), "GEO-2028.1 (synthetic)")
out["percentiles"] = {"aged": {k: str(money(v)) for k, v in aged.items()},
    "p60_aged": str(money(interpolate(aged, 60))), "p60_geo": str(money(interpolate(geo["points"], 60))),
    "pos_104000_aged": market_position(D(104000), aged), "pos_150000_aged": market_position(D(150000), aged)}
# 2 incentive
metrics = [{"name": "revenue $m", "weight": D("0.4"), "threshold": D(940), "target": D(1000), "max": D(1080), "actual": D(1012)},
           {"name": "operating margin %", "weight": D("0.4"), "threshold": D("11.0"), "target": D("12.5"), "max": D("14.0"), "actual": D("12.1")},
           {"name": "customer index", "weight": D("0.2"), "threshold": D(70), "target": D(75), "max": D(82), "actual": D(79)}]
fund = pool_funding(metrics, gate={"actual": D(118), "minimum": D(90)})
out["funding"] = {"pct": str(fund["funding_pct"]), "lines": [(n, str(p), str(w)) for n, p, w in fund["lines"]],
                  "gated": str(pool_funding(metrics, gate={"actual": D(85), "minimum": D(90)})["funding_pct"])}
Y0, Y1 = date(2028, 1, 1), date(2028, 12, 31)
plan = {"id": "HW-AIP-2028", "entry_cutoff": date(2028, 10, 1), "pay_date": date(2029, 3, 15)}
people = {
 "A (full year)": {"emp": {"plan": plan["id"], "hire_date": date(2019, 5, 1)},
     "seg": [dict(start=Y0, end=Y1, salary=D(96000), target_pct=D(10), fte=D(1))], "rating": 3},
 "B (promoted 1 Jul)": {"emp": {"plan": plan["id"], "hire_date": date(2021, 2, 1)},
     "seg": [dict(start=Y0, end=date(2028, 6, 30), salary=D(104000), target_pct=D(10), fte=D(1)),
             dict(start=date(2028, 7, 1), end=Y1, salary=D(121000), target_pct=D(15), fte=D(1))], "rating": 4},
 "C (0.6 FTE, 8 weeks unpaid leave)": {"emp": {"plan": plan["id"], "hire_date": date(2017, 9, 1)},
     "seg": [dict(start=Y0, end=date(2028, 3, 31), salary=D(88000), target_pct=D(10), fte=D("0.6")),
             dict(start=date(2028, 4, 1), end=date(2028, 5, 26), salary=D(88000), target_pct=D(10), fte=D("0.6"), paid=False),
             dict(start=date(2028, 5, 27), end=Y1, salary=D(88000), target_pct=D(10), fte=D("0.6"))], "rating": 3},
 "D (hired 14 Sep)": {"emp": {"plan": plan["id"], "hire_date": date(2028, 9, 14)},
     "seg": [dict(start=date(2028, 9, 14), end=Y1, salary=D(110000), target_pct=D(10), fte=D(1))], "rating": 3},
 "E (hired 12 Oct)": {"emp": {"plan": plan["id"], "hire_date": date(2028, 10, 12)},
     "seg": [dict(start=date(2028, 10, 12), end=Y1, salary=D(99000), target_pct=D(10), fte=D(1))], "rating": 3},
 "F (retired 30 Nov)": {"emp": {"plan": plan["id"], "hire_date": date(2001, 1, 8), "leave_date": date(2028, 11, 30), "leaver_reason": "retirement"},
     "seg": [dict(start=Y0, end=date(2028, 11, 30), salary=D(132000), target_pct=D(15), fte=D(1))], "rating": 3},
 "G (resigned 31 Jan 2029)": {"emp": {"plan": plan["id"], "hire_date": date(2020, 3, 2), "leave_date": date(2029, 1, 31), "leaver_reason": "resignation"},
     "seg": [dict(start=Y0, end=Y1, salary=D(91000), target_pct=D(10), fte=D(1))], "rating": 4},
}
rows = []; elig_people = []
for k, v in people.items():
    ok, why = eligibility(v["emp"], plan); tgt = prorated_target(v["seg"], Y0, Y1)
    rows.append([k, ok, why, str(tgt)])
    if ok: elig_people.append({"id": k, "target": tgt, "rating": v["rating"]})
aw = awards(elig_people, fund["funding_pct"])
out["incentive_people"] = rows
out["incentive_awards"] = {"pool": str(aw["pool"]), "requested": str(aw["requested"]), "scale": str(aw["scale"]),
                           "awards": {k: str(v) for k, v in aw["awards"].items()}, "paid": str(aw["paid"])}
# fixture-wide pool: 4,200 US employees, targets 8-20% by grade, ratings as in R32 fixture distribution
us = []
for i in range(4200):
    g = R.choices([7, 8, 9, 10, 11], [20, 30, 25, 15, 10])[0]
    sal = D(str(round(98000 * 1.12 ** (g - 9) * R.gauss(0.98, 0.09))))
    us.append({"id": f"US{i:05d}", "target": money(sal * {7: D(8), 8: D(10), 9: D(12), 10: D(15), 11: D(20)}[g] / 100),
               "rating": R.choices([1, 2, 3, 4, 5], [2, 8, 55, 27, 8])[0]})
fa = awards(us, fund["funding_pct"])
out["fixture_pool"] = {"n": len(us), "targets": str(sum(e["target"] for e in us)), "pool": str(fa["pool"]),
                       "requested": str(fa["requested"]), "scale": str(fa["scale"]), "paid": str(fa["paid"])}
# 3 statement
e = {"id": "US01544", "currency": "USD", "old_salary": D(104000), "new_salary": D(107900), "bonus": D("12846.11"),
     "pension_er": D("4316.00"), "benefits_er": D("11240.00"), "readback_id": "RB-2029-04-US-0007",
     "batch_id": "MB-2029-US-03", "bonus_run": "AIP-2028-R2", "pension_file": "PRV-2029-03", "benefits_id": "BEN-2029-US01544"}
st = statement(e)
good = "Your base salary rises by 3,900 (3.8%) to 107,900 from 1 April. Your 2028 incentive of 12,846.11 was paid in March."
bad = "Your base salary rises by 3,900 (3.75%) to 107,900, and we guarantee a similar rise next year; your peers earn 2% less."
out["statement"] = {"lines": [(a, str(b), s) for a, b, s in st["lines"]], "increase_pct": str(st["increase_pct"]),
                    "total": str(st["total_cash_and_benefits"]), "check_good": check_narrative(good, st), "check_bad": check_narrative(bad, st)}
# 4 calibration
props = []
for i in range(420):
    m = f"M{i // 30:02d}"; lenient = m == "M07"
    r = R.choices([1, 2, 3, 4, 5], [0, 2, 30, 50, 18] if lenient else [2, 8, 55, 27, 8])[0]
    lo, hi = {1: (0, 0), 2: (0, 1.5), 3: (2.5, 4.0), 4: (3.5, 5.5), 5: (4.5, 7.0)}[r]
    pp = round(R.uniform(lo, hi), 1) if i % 97 else round(hi + 2.0, 1)
    props.append({"id": f"P{i:03d}", "manager": m, "rating": r, "proposed_pct": pp, "guide_lo": lo, "guide_hi": hi,
                  "group": R.choice("FM")})
props.append({"id": "P420", "manager": "M99", "rating": 5, "proposed_pct": 6.0, "guide_lo": 4.5, "guide_hi": 7.0, "group": "F"})
cal = calibration(props)
out["calibration"] = {"org_top_share": cal["org_top_share"], "flags": cal["flags"], "group_top_share": cal["group_top_share"]}
# 5 EU: German entity, 1,100 workers, categories = grades 7-11, hourly pay; seeded 6.4% gap in grade 10
de = []
for i in range(1100):
    g = R.choices([7, 8, 9, 10, 11], [20, 30, 25, 15, 10])[0]; sex = R.choice("FM")
    base = 72000 * 1.12 ** (g - 9) / 1650 * R.gauss(1.0, 0.06) * (0.936 if (g == 10 and sex == "F") else 1.0)
    var = base * (R.choice([0, 0.08, 0.12]) if g >= 9 else 0)
    de.append({"id": f"DE{i:04d}", "sex": sex, "category": f"G{g}", "hourly_basic": D(str(round(base, 2))),
               "hourly_variable": D(str(round(var, 2))), "hourly_total": D(str(round(base + var, 2)))})
ind = art9_indicators(de)
sub = date(2027, 6, 7)
cats = ind["g_categories"]
justified = {"G11": True}
remedied = {"G8": date(2027, 10, 1)}
jpa = {c: jpa_status(c, v["total_gap"], justified.get(c, False), remedied.get(c), sub, date(2027, 12, 8)) for c, v in cats.items()}
out["eu"] = {"indicators": json.loads(json.dumps(ind, default=str)), "jpa": jpa,
             "cadence": {n: [y for y in range(2026, 2036) if reporting_due(n, y) == "report"] for n in (1100, 180, 120)},
             "deadline": add_months(sub, 6).isoformat()}
# 6 LTI
u = lti_units(D(900000), D("48.20"), {"PSU": D("0.6"), "RSU": D("0.4")})
peers = [0.041, 0.188, -0.032, 0.097, 0.153, 0.072, 0.121, 0.009, 0.211, 0.064, 0.134, -0.081, 0.102, 0.089, 0.176]
pr = percentile_rank(0.112, peers)
out["lti"] = {"units": u, "rsu_vest": [(d.isoformat(), n) for d, n in vesting(u["RSU"], date(2028, 3, 1), "ratable3")],
              "psu_vest": [(d.isoformat(), n) for d, n in vesting(u["PSU"], date(2028, 3, 1), "cliff3")],
              "rank": pr, "vest_pct": rtsr_vesting(pr, False), "vest_pct_if_negative": rtsr_vesting(pr, True),
              "psu_earned": int(u["PSU"] * rtsr_vesting(pr, False) / 100),
              "burn_rate": str(burn_rate(1_840_000, 212_500_000))}
# 7 benefits & pensions
rule = {"version": "MED-US-2028.2", "classes": {"salaried", "hourly"}, "min_hours": 30, "waiting_days": 30, "entry": "first_of_month_after"}
out["benefits"] = [benefit_eligibility({"class": c, "weekly_hours": h, "hire_date": hd}, rule, date(2028, 5, 1)) | {"case": k}
                   for k, c, h, hd in [("full-time hired 3 Mar", "salaried", 40, date(2028, 3, 3)),
                                       ("full-time hired 14 Apr", "salaried", 40, date(2028, 4, 14)),
                                       ("part-time 24 h", "hourly", 24, date(2027, 6, 1)),
                                       ("contractor", "contractor", 40, date(2027, 1, 4))]]
out["life_event"] = [life_event_window(date(2028, 6, 10), date(2028, 7, 9), 30), life_event_window(date(2028, 6, 10), date(2028, 7, 11), 30)]
out["uk_ae"] = [(a, str(p), uk_ae(a, 67, D(p))["category"], str(uk_ae(a, 67, D(p))["qualifying_earnings"]))
                for a, p in [(30, 28000), (20, 18000), (45, 8000), (40, 5200), (68, 30000), (35, 61000)]]
hi_pay = [D(420000) / 24] * 24; mid_pay = [D(96000) / 24] * 24
out["k401"] = {"high": {k: str(v) for k, v in k401(hi_pay, D(8), [(D(3), D(1)), (D(2), D("0.5"))]).items()},
               "mid": {k: str(v) for k, v in k401(mid_pay, D(6), [(D(3), D(1)), (D(2), D("0.5"))]).items()}}
exp = {"US00011": D("480.00"), "US00012": D("312.50"), "US00013": D("275.00"), "US00014": D("610.25")}
prv = {"US00011": D("480.00"), "US00012": D("321.50"), "US00014": D("610.25"), "US00099": D("150.00")}
out["provider"] = reconcile_provider(exp, prv)
json.dump(out, open("ext_output.json", "w"), indent=1, default=str)
print(json.dumps(out, default=str)[:6000])
