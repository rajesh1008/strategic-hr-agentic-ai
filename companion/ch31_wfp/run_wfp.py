"""Run every R35 workforce-planning example and write outputs/wfp_output.{json,txt}. Synthetic."""
import json, math, os
from datetime import date
import numpy as np
from wfp_data import SEED, QUARTERS, STATES
import markov, survival, demand, fan, skills_bbba as sb, allocate, controls as C

PRINTED_FAN = {"base": (131, 21, 0, 0, 17, 0), "plan": (120, 21, 6, 0, 12, 5), "high": (113, 20, 8, 0, 6, 15)}
out, txt = {}, []
def T(s=""): txt.append(s)

# 1 capacity and bridge
cap = demand.capacity_table("plan"); out["capacity"] = cap
T("Capacity (synthetic), plan reading, FTE = volume x hours x (1 - absorbed) / (412.5 h x 0.80)")
T(f"{'role':14}{'driver':26}{'volume/q':>9}{'h/unit':>7}{'FTE now':>8}{'FTE plan':>9}{'freed':>6}")
for r in cap:
    T(f"{r['role']:14}{r['driver']:26}{r['volume_q']:>9,}{r['hours_per_unit']:>7.2f}{r['fte_today']:>8.1f}{r['fte_after']:>9.1f}{r['freed_fte']:>6.1f}")
be = {r: round(demand.volume_break_even(r), 3) for r in ("hr_admin", "payroll_admin", "site_admin")}
out["volume_break_even"] = be
T("volume growth that uses up the plan absorption: " + ", ".join(f"{k} {v:.1%}" for k, v in be.items()))
br = demand.bridge(); out["bridge"] = br
T(""); T("Headcount bridge at 2028-06-30 (synthetic)")
T(f"HRIS heads 135; budget positions 138 (gap {br['budget_gap']}); payroll payees 137 (gap {br['payroll_gap']}); FTE 128.6 (gap {br['fte_gap']})")
for k, v in br["explained"].items(): T(f"  explained  {k}: {v}")
T(f"  unexplained exceptions: {br['exceptions'] or 'none'}")

# 2 Markov
P, n = markov.estimate_P(); N, eq = markov.expected_quarters_remaining(P)
stock = [19, 14, 102, 0]
path, exits = markov.project(stock, P, 6)
draws = markov.posterior_draws(n=4000, rng=np.random.default_rng(SEED))
k = len(STATES); left_i = k
lr = {s: np.percentile(draws[:, i, left_i], [5, 50, 95]).round(4).tolist() for i, s in enumerate(STATES)}
out["markov"] = {"P": P.round(4).tolist(), "person_quarters": n.tolist(), "expected_quarters_before_exit": eq.round(1).tolist(),
                 "projection_no_hires": path.round(1).tolist(), "exits_6q": exits.round(1).tolist(), "leave_rate_90ci": lr}
T(""); T("Markov supply model (synthetic flows 2026Q1-2027Q4; quarterly)")
T("from \\ to       " + "".join(f"{c[:8]:>9}" for c in STATES + ["left", "moved"]) + "   n")
for i, s in enumerate(STATES):
    T(f"{s:16}" + "".join(f"{x:>9.3f}" for x in P[i]) + f"{int(n[i]):>5}")
T("expected quarters before exit: " + ", ".join(f"{s} {v:.1f}" for s, v in zip(STATES, eq)))
T("no-hire projection of 135 (hr, payroll, site, platform) by quarter:")
for q, row in enumerate(path): T(f"  q{q}: " + "  ".join(f"{x:6.1f}" for x in row) + f"   total {row.sum():6.1f}")
T(f"exits over 6 quarters: left {exits[0]:.1f}, moved {exits[1]:.1f}")
T("90% interval, quarterly leave rate: " + "; ".join(f"{s} {v[0]:.3f}-{v[2]:.3f}" for s, v in lr.items()))

# 3 survival
t, e = survival.synthetic_spells(); km = survival.kaplan_meier(t, e)
naive4, km4 = survival.naive_leaver_share(t, e, 4), survival.km_leaver_share(km, 4)
naive8, km8 = survival.naive_leaver_share(t, e, 8), survival.km_leaver_share(km, 8)
bh = survival.band_hazards(km)
out["survival"] = {"n": len(t), "events": int(e.sum()), "censored": int((1 - e).sum()),
                   "leave_by_q4": {"naive": round(naive4, 3), "km": round(km4, 3)},
                   "leave_by_q8": {"naive": round(naive8, 3), "km": round(km8, 3)},
                   "band_hazards": {k: round(v, 4) for k, v in bh.items()},
                   "true_hazards": {"q1-q4": 0.06, "q5-q12": 0.025},
                   "annual_to_quarterly": {"0.15": [round(0.15 / 4, 4), round(survival.annual_to_quarterly(0.15), 4)]}}
T(""); T(f"Kaplan-Meier leaver curve (synthetic spells: {len(t)}, leavers {int(e.sum())}, still employed at data cut {int((1-e).sum())})")
T(f"share gone by 4 quarters: naive {naive4:.3f}, KM {km4:.3f};  by 8 quarters: naive {naive8:.3f}, KM {km8:.3f}")
T("quarterly hazard by tenure band (KM): " + ", ".join(f"{k} {v:.4f}" for k, v in bh.items()) + "  (generating values 0.06, 0.025)")
T(f"15% a year as a quarterly rate: p/4 = {0.15/4:.4f}; 1-(1-p)^(1/4) = {survival.annual_to_quarterly(0.15):.4f}")

# 4 fan re-implementation check and Monte Carlo
T(""); T("Companion glide (role-level re-implementation) against the printed fan")
T("case     end leave redep risk hires carry   printed")
chk = {}
for c in ("base", "plan", "high"):
    r = fan.glide(c); row = (r["end"], r["leavers"], r["redeployed"], r["at_risk"], r["hires"], r["carried"])
    chk[c] = {"companion": row, "printed": PRINTED_FAN[c]}
    T(f"{c:6}" + "".join(f"{x:>6}" for x in row) + "   " + " ".join(str(x) for x in PRINTED_FAN[c]))
out["fan_check"] = chk
mc = fan.monte_carlo(10_000, SEED); out["monte_carlo"] = mc
T(""); T(f"Monte Carlo on the plan case (synthetic): {mc['n']:,} paths, seed {mc['seed']}")
T(f"roles at end of 2029: P10 {mc['end_p10_p50_p90'][0]:.0f}, P50 {mc['end_p10_p50_p90'][1]:.0f}, P90 {mc['end_p10_p50_p90'][2]:.0f}")
T(f"P(any role at risk by 2029Q4) = {mc['p_any_at_risk']:.3f} (Monte Carlo s.e. {mc['p_any_se']:.4f})")
T(f"roles at risk: P50 {mc['risk_p50_p90_p95'][0]:.0f}, P90 {mc['risk_p50_p90_p95'][1]:.0f}, P95 {mc['risk_p50_p90_p95'][2]:.0f}; distribution {mc['risk_hist'][:6]}...")
T(f"mean surplus role-quarters carried {mc['carry_mean']:.1f}; mean hires {mc['hires_mean']:.1f}")
mc0 = fan.monte_carlo(10_000, SEED, shock_sd=0.0)
out["monte_carlo_no_common_shock"] = {"p_any_at_risk": mc0["p_any_at_risk"], "p_any_se": mc0["p_any_se"], "end_p10_p50_p90": mc0["end_p10_p50_p90"]}
T(f"without the common shock (roles independent): P(any at risk) = {mc0['p_any_at_risk']:.3f} (s.e. {mc0['p_any_se']:.4f}); end P10/P50/P90 {mc0['end_p10_p50_p90']}")
# sensitivity: one driver at a time to its pessimistic edge
sens = {}
rng = np.random.default_rng(SEED)
for name, kw in {"attrition at half": {"attrition": {k: v / 2 for k, v in fan.ATTRITION.items()}},
                 "absorption at high reading": {"readings": None, "case": "high"},
                 "volume -4% a year": {"growth": -0.04},
                 "no redeployment slots": {"redeploy": {"hr_admin": 0, "payroll_admin": 0, "site_admin": 0}}}.items():
    case = kw.pop("case", "plan")
    r = fan.glide(case, **{k: v for k, v in kw.items() if v is not None})
    sens[name] = {"end": r["end"], "at_risk": r["at_risk"], "carried": r["carried"]}
out["sensitivity"] = sens
T("one driver at a time (deterministic): " + "; ".join(f"{k}: end {v['end']}, at risk {v['at_risk']}, carried {v['carried']}" for k, v in sens.items()))

# 5 skills and BBBA
sup = sb.skills_supply(stock); g = sb.gaps(sup)
out["skills"] = {"supply": {k: [float(x) for x in v] for k, v in sup.items()}, "gap": {k: [float(x) for x in v] for k, v in g.items()}}
T(""); T("Skills gap, people at level 3+ (demand - supply; positive = short), by quarter " + " ".join(QUARTERS))
for s in g: T(f"  {s:24}" + "".join(f"{x:>7.1f}" for x in g[s]))
choices = {}
for s in g:
    peak = max(g[s]); choices[s] = {"peak_gap": float(peak), "need_by_q4": sb.choose(max(peak, 0), 4), "need_by_q1": sb.choose(max(peak, 0), 1)}
claimed = dict(sb.OPTIONS); claimed["automate"] = dict(claimed["automate"], status="Claimed")
choices["agent_operations"]["automate_claimed_cost"] = sb.option_cost("automate", claimed["automate"], 4)
choices["agent_operations"]["option_costs_q4"] = {k: (None if math.isinf(v) else round(v)) for k, v in
                                                  ((k, sb.option_cost(k, o, 4)) for k, o in sb.OPTIONS.items())}
out["bbba"] = choices
T("Expected cost per person-equivalent, need by 2029Q2: " + ", ".join(f"{k} {('n/a' if v is None else f'£{v:,}')}" for k, v in choices["agent_operations"]["option_costs_q4"].items()))
for s, c in choices.items():
    if c["peak_gap"] > 0:
        T(f"  {s}: peak gap {c['peak_gap']:.1f}; by 2029Q2 -> {c['need_by_q4'][0]} (£{c['need_by_q4'][1]:,}); by 2028Q3 -> {c['need_by_q1'][0]}")

# 6 allocation
al = allocate.solve(seat_weeks=30); sweep = {w: sum(allocate.solve(seat_weeks=w)["at_risk"].values()) for w in (21, 30, 33, 41, 60)}
out["allocation"] = {"surplus": allocate.SURPLUS, "vacancies": allocate.VACANCIES, "result_30_weeks": al, "at_risk_by_seat_weeks": sweep}
T(""); T(f"Allocation stress test (high case, attrition halved, no ring-fenced slots): surplus {allocate.SURPLUS}")
T(f"vacancies {allocate.VACANCIES}; training seat-weeks 30")
T(f"  integer allocation {al['allocation']}; roles still at risk {al['at_risk']}; seat-weeks used {al['seat_weeks_used']}")
T(f"  objective {al['objective']:.0f} (LP relaxation {al['lp_objective']:.0f}); shadow prices {al['shadow_prices']}")
T("  roles at risk by seat-weeks available: " + ", ".join(f"{w}: {v}" for w, v in sweep.items()))

# 7 controls demo
reg = C.ToolRegistry(); agent = C.make_agent("wfp.scenarios")
events = []
def ev(label, f):
    try: r = f(); events.append((label, "allowed", str(r)[:60]))
    except C.BoundaryError as x: events.append((label, "refused", str(x)))
ev("register get_employees as planning tool", lambda: reg.register("get_employees", lambda: [], {"employee_id", "age", "rating"}, "planning"))
reg.register("run_scenario", lambda: [C.RoleCount("Manchester", "hr_admin", 11)], {"site", "role", "count"}, "planning")
ev("agent calls run_scenario", lambda: reg.call(agent, "run_scenario"))
ev("grant agent 'decide' scope", lambda: C.grant(agent, "decide"))
panel = C.Principal("p.okafor", "human", {"selection_panel", "panel_chair"}, {"select"}, b"k1")
hrd = C.Principal("h.marsh", "human", {"hr_director"}, set(), b"k2")
counsel = C.Principal("counsel.1", "human", {"employment_counsel"}, set(), b"k3")
m_bad = C.Method("v1", date(2028, 3, 20), {f"SC-{i}": "FAIL" if i <= 4 else ("WARN" if i == 6 else "PASS") for i in range(1, 9)})
m_ok = C.Method("v2", date(2028, 4, 24), {f"SC-{i}": "PASS" for i in range(1, 9)}, impact_table_reviewed=True)
kw = dict(employee_ref="case-7731", outcome="selected_for_redundancy", panel=("p.okafor", "a.manager2"),
          rationale="scores on certified skills, qualifications, attendance (protected absence excluded), live discipline",
          effective=date(2028, 7, 3), appeal_route="appeal manager within ten business days")
ev("agent creates adverse decision", lambda: C.decide(agent, m_ok, **kw))
ev("panel decides with matrix v1", lambda: C.decide(panel, m_bad, **kw))
dec = C.decide(panel, m_ok, **kw); events.append(("panel decides with matrix v2", "allowed", dec.digest()[:12]))
disp = C.Dispatcher("svc-token-dispatch", {"p.okafor": b"k1", "h.marsh": b"k2", "counsel.1": b"k3"})
ap = [C.sign(panel, dec.digest(), "panel_chair"), C.sign(hrd, dec.digest(), "hr_director")]
ev("dispatch with agent's token", lambda: disp.dispatch_notice("agent-token", dec, ap, date(2028, 6, 1)))
ev("dispatch without counsel sign-off", lambda: disp.dispatch_notice("svc-token-dispatch", dec, ap, date(2028, 6, 1)))
ap3 = ap + [C.sign(counsel, dec.digest(), "employment_counsel")]
import dataclasses
dec_edit = dataclasses.replace(dec, rationale=dec.rationale + "; also lower flexibility")
ev("dispatch an edited decision with old approvals", lambda: disp.dispatch_notice("svc-token-dispatch", dec_edit, ap3, date(2028, 6, 1)))
ev("dispatch before the legal floor", lambda: disp.dispatch_notice("svc-token-dispatch", dec, ap3, date(2028, 7, 10)))
ev("dispatch with all conditions met", lambda: disp.dispatch_notice("svc-token-dispatch", dec, ap3, date(2028, 6, 1)))
ev("agent signs an approval", lambda: C.sign(agent, dec.digest(), "hr_director"))
draft = "Manchester: HW-310003, 310009 (HR admin), absence above 20 days; consider Priya Shah"
ev("screen a draft naming people", lambda: (_ for _ in ()).throw(C.BoundaryError(str(C.screen_output(draft, ["Priya Shah"])))) if C.screen_output(draft, ["Priya Shah"]) else "clean")
out["controls"] = events
T(""); T("Adverse-decision boundary (synthetic demo)")
for a, b, c in events: T(f"  {b:8} {a}: {c}")
os.makedirs("outputs", exist_ok=True)
json.dump(out, open("outputs/wfp_output.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
open("outputs/wfp_output.txt", "w").write("\n".join(txt) + "\n")
print("\n".join(txt))
