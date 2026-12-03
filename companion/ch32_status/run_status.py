"""Run every Chapter 32 status, agency, cost and org-design demonstration. Synthetic; no model."""
import json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ch31_wfp"))
import skills_bbba as BB
from datetime import date
import rules as R, classify as C, agency as A, lifecycle as L, cost as K, orgdesign as O, status_data as D

out, txt = {}, []
def say(s=""): txt.append(s)

# 1 voice map: non-employee populations (VM-5)
gaps = [c for c in D.CONTINGENT if not c["on_map"]]
say("Voice map 2028-01, VM-5 (people who work for Hartwell but are not its employees)")
for c in D.CONTINGENT:
    say(f"  {c['id']}  {c['n']:>4}  {c['juris']:<3} {'on map ' if c['on_map'] else 'MISSING'}  {c['who']} ({c['via']})")
say(f"VM-5 gaps: {len(gaps)} populations, {sum(c['n'] for c in gaps)} people; on map: {sum(c['n'] for c in D.CONTINGENT if c['on_map'])}")
out["vm5"] = {"gaps": len(gaps), "people_missing": sum(c["n"] for c in gaps), "total": sum(c["n"] for c in D.CONTINGENT)}
say()

# 2 rule register
say(f"Rule register: {len(R.RULES)} records; problems: {R.check_register() or 0}")
say()

# 3 status reviews
out["reviews"] = {}
for e in D.ENGAGEMENTS:
    props = C.propose_facts(e["sow"])
    facts = C.attest(props, "Hartwell employment counsel", e["attest"], e["extra"])
    pk = C.status_review(e, facts, e["on"])
    out["reviews"][e["id"]] = pk
    flips = [p["fact"] for p in props if p["fact"] in e["attest"] and e["attest"][p["fact"]] != p["value"]]
    say(f"{e['id']} {e['juris']:<6} engaged as {e['engaged_as']:<16} proposals {len(props)}, overturned by counsel {flips or 'none'}")
    say(f"   tests: {', '.join(t[0] + ' (' + t[1] + ')' for t in pk['tests'])}")
    say(f"   toward employee {pk['toward_employee']}, toward independent {pk['toward_independent']}, unknown {pk['unknown']}; risk {pk['misclassification_risk']}")
    if pk["core_note"]:
        say(f"   {pk['core_note']}")
    if "US-CA-ABC" in pk["indicators"]:
        say(f"   ABC: {pk['indicators']['US-CA-ABC']}")
    for pr in pk["problems"]:
        say(f"   {pr}")
    say(f"   route: {pk['route']}; status recorded by engine: {pk['status']}")
# effective dating: the same facts either side of 22 January 2027
e = dict(D.ENGAGEMENTS[1]); facts = C.attest(C.propose_facts(e["sow"]), "counsel", e["attest"], e["extra"])
for d in (date(2027, 1, 21), date(2027, 1, 22)):
    pk = C.status_review(e, facts, d)
    say(f"E2 on {d}: tests {[t[0] for t in pk['tests'] if t[1] != 'hypothetical']}")
pk = C.status_review(e, facts, date(2026, 6, 1))
say(f"E2 on 2026-06-01: {pk['problems']}")
say()

# 4 exemption and retro ledger
out["exempt"] = [C.exemption_review(x, date(2027, 6, 1)) for x in D.EXEMPT]
for r in out["exempt"]:
    say(f"{r['id']}: {r['result']:<16} {r['why']}")
led = C.retro_ledger(D.X2_WEEKS, regular_rate=16.0, lookback_weeks=104, as_of_week=26)
out["retro"] = led
say(f"X2 retro ledger: {len(led['lines'])} weeks over 40 hours, {sum(l[1] for l in led['lines']):.0f} overtime hours, estimate {led['estimate']:.2f} ({led['status']})")
say()

# 5 agency clocks
out["awr"] = {}
for k, wks in D.AWR.items():
    r = A.awr_clock(wks); out["awr"][k] = r["complete_week"]
    say(f"AWR {k:<22} completes week {r['complete_week']}  {[t[1] for t in r['trace'] if 'complete' not in t[1]]}")
out["aueg"] = {}
for k, asg in D.AUEG.items():
    r = A.aueg_clock(asg); out["aueg"][k] = {kk: str(v) for kk, v in r.items()}
    say(f"AUeG {k:<16} counted from {r['counted_from']}, maximum end {r['max_end']}, over maximum {r['over_max']}, equal pay from {r['equal_pay_from']}")
say(f"BetrVG s.7 vote, deployed 2027-01-04: on 2027-04-04 {A.betrvg_vote(date(2027,1,4), date(2027,4,4))}, on 2027-04-05 {A.betrvg_vote(date(2027,1,4), date(2027,4,5))}")
de_req = {"council_s99_consent": False, "designated_as_aueg": False, "agency_permit": True, "hartwell_instructs": True}
out["de_checks_E4"] = A.before_assignment_de(de_req)
for x in out["de_checks_E4"]:
    say(f"E4 {x}")
out["india"] = A.india_contract_labour(D.HYD)
for x in out["india"]:
    say(f"{D.HYD['id']}: {x}")
say()

# 6 borrow re-priced (Chapter 31 synthetic options: build 14,167; buy 25,606; borrow 27,518 at 26,000 and p 0.95)
uk52 = K.uk_agency_cost(52, 362.3188, 410.0, 0.15, 0.20)
uk52_flat = K.uk_agency_cost(52, 362.3188, 410.0, 0.15, 0.20, qualify_week=None)
uk12 = K.uk_agency_cost(12, 362.3188, 410.0, 0.15, 0.20)
de24 = K.de_agency_cost(24, 3000.0, 3450.0, 0.21, 0.18)
def ch31(cost):  # Chapter 31's own expected-cost function, lead 1 quarter, p 0.95, need within 4 quarters
    return round(BB.option_cost("borrow", {"cost": cost, "lead": 1, "p": 0.95}, 4), 2)
out["borrow"] = {"uk52": uk52, "uk52_flat": uk52_flat, "uk12": uk12, "de24": de24,
                 "ch31_borrow": ch31(26000), "uk52_flat_expected": ch31(uk52_flat["total"]),
                 "uk52_expected": ch31(uk52["total"]), "uk12_expected": ch31(uk12["total"]),
                 "ch31_buy": round(BB.option_cost("buy", BB.OPTIONS["buy"], 4), 2),
                 "ch31_build": round(BB.option_cost("build", BB.OPTIONS["build"], 4), 2)}
b = out["borrow"]
say(f"Chapter 31 expected cost per person-equivalent: build {b['ch31_build']:,.2f}; buy {b['ch31_buy']:,.2f}; borrow {b['ch31_borrow']:,.2f}")
say(f"UK agency, 52 weeks, no AWR step: total {uk52_flat['total']:,.2f}; expected {b['uk52_flat_expected']:,.2f}")
say(f"UK agency, 52 weeks, equal basic pay from week 13: weekly {uk52['weekly_before']:.2f} -> {uk52['weekly_after']:.2f}; total {uk52['total']:,.2f}; expected {b['uk52_expected']:,.2f}")
say(f"UK agency, 12-week bridge: total {uk12['total']:,.2f}; expected {b['uk12_expected']:,.2f}")
say(f"DE agency, 24-month need: monthly {de24['monthly_before']} -> {de24['monthly_after']} from month 10; total for 18 months {de24['total']:,.2f}; unfillable months {de24['unfillable_months']}")
say()

# 7 lifecycle and dispatcher
key = b"dispatcher-own-credential"; akeys = {"Budget owner": b"bo-key"}
disp = L.Dispatcher(key, akeys)
log = []
def tryit(label, fn):
    try:
        r = fn(); log.append((label, r if isinstance(r, str) else "ok"))
    except PermissionError as ex:
        log.append((label, f"REFUSE: {ex}"))
rec = {"id": "BR-UK-07", "juris": "UK", "role": "data-quality analyst", "weeks": 52, "state": "requested"}
tryit("agent moves to status_reviewed", lambda: L.move(rec, "status_reviewed", L.AGENT, "counsel", "pk-E3"))
tryit("counsel without packet", lambda: L.move(rec, "status_reviewed", "Counsel", "counsel"))
tryit("counsel with packet", lambda: L.move(rec, "status_reviewed", "Counsel", "counsel", "pk-E3"))
tryit("ER informs representatives", lambda: L.move(rec, "representatives_informed", "Gareth's contact", "employee_relations", "pack"))
tryit("approve", lambda: L.move(rec, "approved", "Budget owner", "budget_owner", "sig"))
good = {"by": "Budget owner", "sig": L.sign(akeys["Budget owner"], "Budget owner", L.digest(rec))}
tryit("dispatch, wrong signature", lambda: disp.activate(rec, {"by": "Budget owner", "sig": "x"}, date(2027, 3, 8), {"awr_week": 12}))
tryit("dispatch, no equal-terms date", lambda: disp.activate(rec, good, date(2027, 3, 8), {"awr_week": 12}))
rec["equal_terms_from_week"] = 13
good = {"by": "Budget owner", "sig": L.sign(akeys["Budget owner"], "Budget owner", L.digest(rec))}
tryit("dispatch, signed and dated", lambda: disp.activate(rec, good, date(2027, 3, 8), {"awr_week": 12}))
de = {"id": "BR-DE-02", "juris": "DE", "state": "requested"}
L.move(de, "status_reviewed", "Counsel", "counsel", "pk-D1")
tryit("DE inform without s.99 consent", lambda: L.move(de, "representatives_informed", "ER", "employee_relations", "email"))
L.move(de, "representatives_informed", "ER", "employee_relations", "s99-consent"); L.move(de, "approved", "Budget owner", "budget_owner", "sig")
sg = {"by": "Budget owner", "sig": L.sign(akeys["Budget owner"], "Budget owner", L.digest(de))}
tryit("DE dispatch past 18 months", lambda: disp.activate(de, sg, date(2027, 11, 15), {"over_max": True}))
out["lifecycle"] = log
for a, b in log:
    say(f"{a:<34} {b}")
say()

# 8 organisation design
pos = O.build_tree(D.SEED, D.UNITS)
before = O.spans_layers(pos)
after = O.spans_layers(O.remove_layer(pos, "UK field", "area"))
out["spans"] = {"before": before, "after_uk": after["UK field"]}
for u, v in before.items():
    say(f"{u:<15} positions {v['positions']:>4} managers {v['managers']:>3} median span {v['median_span']:>4} narrow {v['narrow_share']:.3f} layers {v['layers']}")
v = after["UK field"]
say(f"UK field without the area layer: managers {v['managers']} median span {v['median_span']} layers {v['layers']}")
out["rights"] = O.check_rights(D.RIGHTS)
say(f"Decision-rights check: {out['rights']}")
rnd = random.Random(D.SEED)
teams = ["dispatch-N", "dispatch-S", "field-N", "field-S", "stores", "payroll", "hr-ops", "it-support"]
resp = []
for t in teams:
    for _ in range(rnd.choice([8, 14, 22, 31, 40])):
        k = rnd.randint(1, 3)
        resp.append({"team": t, "depends_on": rnd.sample([x for x in teams if x != t], k)})
dep = O.team_dependencies(resp)
out["dependencies"] = {"respondents": len(resp), "shown": len(dep["pairs_shown"]), "hidden": dep["pairs_hidden"], "teams_below_min": dep["teams_below_min"]}
say(f"Team dependency survey: {len(resp)} respondents; team pairs shown {len(dep['pairs_shown'])}, hidden {dep['pairs_hidden']}; teams below 10 respondents {dep['teams_below_min']}")
try:
    O.team_dependencies([{"team": "x", "depends_on": [], "email_to": "y"}])
except ValueError as ex:
    say(f"Metadata input: {ex}")
out["triggers"] = {}
for c in D.CHANGES:
    t = O.triggers(c); out["triggers"][c["id"]] = t
    say(f"{c['id']} {c['juris']} {c['what']}: {len(t)} trigger(s)")
    for x in t:
        say(f"    [{x[2]}] {x[1]} ({x[3]})")
    if not t:
        say("    none at this size on the recorded facts; counsel confirms")

json.dump(out, open("outputs/status_output.json", "w"), indent=1, default=str)
open("outputs/status_output.txt", "w", encoding="utf-8").write("\n".join(txt) + "\n")
print("\n".join(txt))
