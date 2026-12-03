"""Run every Chapter 33 addition on synthetic fixtures; write outputs/t33_output.{txt,json}."""
import copy, json
import numpy as np
import t33_data as D, workload as W, teams as H, capability as C, learning as L, experiment as E

out = {}; txt = []
def say(*a): txt.append(" ".join(str(x) for x in a))
f = D.FS_US

# 1 workload
say("Manager week, FS-US, synthetic assumptions (hours)")
say(f"{'span':>5} {'fixed':>6} {'people':>7} {'approve':>8} {'hand-off':>9} {'check':>6} {'coach':>6} {'total':>6}")
rows = {}
for s in (10, 12, 14, 16, 17.5, 18, 20):
    w = W.week(s, f); rows[str(s)] = {k: round(v, 2) for k, v in w.items()}
    say(f"{s:>5} {w['fixed']:6.2f} {w['people']:7.2f} {w['approvals']:8.2f} {w['hand-offs']:9.2f} {w['checking']:6.2f} {w['coaching new starters']:6.2f} {w['total']:6.2f}")
v1 = W.week(14, f, "v1")
say(f"card v1 at span 14: approvals {v1['approvals']:.2f} h, total {v1['total']:.2f} h")
say(f"largest span inside 45 h: card v2 {W.max_span(f)}, card v1 {W.max_span(f, approvals='v1')}")
s2 = W.span_change(212, 170, 14)
say(f"delayering 212 -> 170 supervisors: span {s2:.2f}, week {W.week(s2, f)['total']:.2f} h")
say(f"approval budget at span 14: {W.budget_check(14, f)}; at span {s2:.1f}: {W.budget_check(s2, f)}")
out["workload"] = {"rows": rows, "v1_14": round(v1["total"], 2), "max_span_v2": W.max_span(f), "max_span_v1": W.max_span(f, approvals="v1"),
                   "span_after": round(s2, 2), "week_after": round(W.week(s2, f)["total"], 2)}
say("")
say("Time from proposal to decision, flagged proposals (minutes; 14 a day over 10 h)")
waits = {}
for k in (1, 2, 3):
    r = W.window_wait(14, k, 10, f["flag_minutes_median"], f["clean_seconds"] / 60, f["p_flag"]); waits[k] = r
    say(f"{k} window(s) a day: mean {r['mean_min']}, 95th percentile {r['p95_min']}, mean batch {r['mean_batch']}")
r2 = W.window_wait(14, 2, 10, f["flag_minutes_median"], f["clean_seconds"] / 60, f["p_flag"], flagged_first=False)
say(f"2 windows, arrival order instead of flagged first: mean {r2['mean_min']}, 95th percentile {r2['p95_min']}")
say(f"Little's law, 2 windows: L = {1.4:.1f} an hour x {waits[2]['mean_min'] / 60:.2f} h = {W.little(1.4, waits[2]['mean_min'] / 60):.2f} waiting on average")
out["waits"] = {str(k): v for k, v in waits.items()}; out["waits_fifo"] = r2

# 2 human-agent team
say(""); say("Human-agent team checks (HAT-1 to HAT-8), synthetic designs")
v1steps = copy.deepcopy(D.STEPS_V2)
v1steps = [s for s in v1steps if s["id"] not in ("S5", "S7", "S9")]
for s in v1steps:
    if s["id"] == "S6": s["actor"] = "agent"; s["role"] = "agent:askhartwell"
vendor = copy.deepcopy(D.STEPS_V2)
for s in vendor:
    if s["id"] == "S4": s["actor"] = "agent"; s["role"] = "agent:askhartwell"; s["what"] = "decide proposal under threshold"
    if s["id"] == "S6": s["after"] = "S4"
bench = {"CO-1": 3, "CO-4": 2, "TX-3": 2, "TX-7": 1, "IL-2": 1, "IL-5": 2}
p_low = 0.02; flagged_month_low = round(70 * p_low * 52 / 12, 1)
designs = {
    "v1 (January)": (v1steps, False, 0, 0, bench),
    "vendor default": (vendor, True, 80, 45, bench),
    "v2 (March)": (D.STEPS_V2, True, 80, 45, bench),
    "v2, cover fixed": (D.STEPS_V2, True, 80, 45, {**bench, "TX-7": 2, "IL-2": 2}),
    "v2, agent better": (D.STEPS_V2, True, 80, flagged_month_low, {**bench, "TX-7": 2, "IL-2": 2}),
}
hat = {}
for name, (steps, cap, n, prac, b) in designs.items():
    r = H.check_team(steps, cap, n, prac, b); hat[name] = r
    fails = [k for k, v in r.items() if v]
    say(f"{name:18} passed {8 - len(fails)} of 8" + ("" if not fails else "; " + "; ".join(f"{k} {r[k]}" for k in fails)))
out["hat"] = hat
say(f"sample sizes: detect 5% at 95% needs {H.sample_size(0.05)}; 20 a week detects {H.detectable(20):.1%}; 80 in four weeks {H.detectable(80):.1%}")
say(f"HR operations reading time: 60 a week at 4 minutes = {H.review_hours(60, 4):.1f} h")
out["sampling"] = {"n_5pct": H.sample_size(0.05), "d20": round(H.detectable(20), 4), "d80": round(H.detectable(80), 4)}

# 3 capabilities
say(""); say("Capability checks (CAP-1 to CAP-6), synthetic register")
canvas_tasks = {"approve proposals", "take hand-offs", "check agent work sample", "coach first-year technicians",
                "grade agent conversations", "correct knowledge articles", "validate agent validations", "approve HRIS change exceptions"}
skills = {"SK-CARD", "SK-REFUSE", "SK-HANDOFF", "SK-TRAIL", "SK-GOLDEN", "SK-KB", "SK-HRIS", "SK-CS-TICKET"}
caps = [
    {"id": "CAP-SITE-EXC", "name": "Decide site exceptions on agent proposals", "accountable": ["field_ops_hr_lead"],
     "holders": ["field_supervisor"], "tasks": ["approve proposals", "take hand-offs"], "skills": ["SK-CARD", "SK-REFUSE", "SK-HANDOFF"],
     "bench": {"CO-1": 3, "TX-7": 2, "IL-2": 2}},
    {"id": "CAP-CS-TICKET", "name": "Approve confined-space work on an expired-ticket exception", "accountable": ["site_safety_lead"],
     "holders": ["field_supervisor"], "tasks": ["approve proposals"], "skills": ["SK-CS-TICKET"],
     "bench": {"CO-1": 2, "TX-7": 1, "IL-2": 1}},
    {"id": "CAP-TRAIL", "name": "Read the weekly approval sample", "accountable": ["hr_shared_services_lead"],
     "holders": ["hr_operations"], "tasks": ["check agent work sample"], "skills": ["SK-TRAIL"], "bench": {"HR-OPS": 4}},
    {"id": "CAP-GOLDEN", "name": "Grade agent conversations against the golden set", "accountable": ["quayfen_account_director"],
     "holders": ["review_adviser"], "tasks": ["grade agent conversations", "correct knowledge articles"], "skills": ["SK-GOLDEN", "SK-KB"],
     "bench": {"MNL": 8, "CEB": 6}, "critical": True, "seats": 14, "turnover": 0.20, "ready": 3},
    {"id": "CAP-HRIS-EXC", "name": "Approve HRIS change exceptions", "accountable": ["hyd_site_head", "hr_ops_process_owner"],
     "holders": ["data_validation_analyst", "agent:validator"], "tasks": ["approve HRIS change exceptions"], "skills": ["SK-HRIS"],
     "bench": {"HYD": 6}},
    {"id": "CAP-AUTO", "name": "Validate routine HRIS changes", "accountable": ["hr_ops_process_owner"],
     "holders": ["agent:validator"], "tasks": ["validate agent validations"], "skills": ["SK-HRIS"], "bench": {}},
]
cres = C.check_capabilities(caps, canvas_tasks, skills, D.ABSENCE)
for cid, r in cres.items():
    fails = {k: v for k, v in r.items() if v}
    say(f"{cid:14} " + ("all checks pass" if not fails else "; ".join(f"{k} {v}" for k, v in fails.items())))
out["capabilities"] = cres
say("bench: chance no holder is in, absence 12%: " + ", ".join(f"{n} holder(s) {C.p_uncovered(n, D.ABSENCE):.2%} ({C.uncovered_days(n, D.ABSENCE):.1f} days a year)" for n in (1, 2, 3)))
pc3 = C.pipeline_cover(14, 0.20, 3); pc5 = C.pipeline_cover(14, 0.20, 5)
say(f"review seats: 14 seats, 20% turnover, expected vacancies {pc3['expected_vacancies']}; 3 ready cover a year with p {pc3['p_covered']}, 5 ready with p {pc5['p_covered']}; 90% needs {C.ready_needed(14, 0.20)}")
out["pipeline"] = {"3": pc3, "5": pc5, "need": C.ready_needed(14, 0.20)}

# 4 learning
say(""); say("Marked practice, RS-FS cohort (212 supervisors x 20 practice decisions, synthetic)")
t, ok = L.simulate_practice(212, 20, 240, 0.42, 0.3, 0.55, 0.95, 0.25, D.SEED)
fit = L.fit_wright(t); need = L.reps_to_target(fit["t1"], fit["b"], 90)
say(f"Wright fit: t1 {fit['t1']:.0f} s, b {fit['b']:.3f}, time ratio per doubling {fit['rate_per_doubling']:.3f}; reps to 90 s: {need}")
k1, n1 = int(ok[:, :5].sum()), ok[:, :5].size; k2, n2 = int(ok[:, -5:].sum()), ok[:, -5:].size
w1 = L.wilson(k1, n1); w2 = L.wilson(k2, n2)
say(f"marked correct, reps 1-5: {k1}/{n1} = {k1 / n1:.1%} (Wilson 95% {w1[0]:.1%} to {w1[1]:.1%}); reps 16-20: {k2}/{n2} = {k2 / n2:.1%} ({w2[0]:.1%} to {w2[1]:.1%})")
demo = int((ok[:, -10:].sum(1) >= 9).sum())
say(f"demonstrated (9 of last 10, observed): {demo} of 212; offered more practice: {212 - demo}")
out["learning"] = {"fit": fit, "reps_to_90s": need, "first5": [k1, n1], "last5": [k2, n2], "demonstrated": demo}
recs = {"A completed course only": {"completed": True},
        "B skills-graph inference": {"completed": True, "inferred": True},
        "C 9 of last 10, observed": {"completed": True, "observed": True, "marked": [1] * 9 + [0]},
        "D 9 of last 10, unobserved": {"completed": True, "marked": [1] * 9 + [0]},
        "E six months in work": {"observed": True, "in_work_months": 6}}
for k, r in recs.items():
    say(f"evidence {k}: {L.evidence_level(r)}")
out["evidence"] = {k: L.evidence_level(r) for k, r in recs.items()}
for purpose, opt in [("offer development", False), ("readiness for an opted-in panel", False), ("readiness for an opted-in panel", True),
                     ("redundancy selection", True), ("performance rating", True), ("bonus modifier", True)]:
    ok_, why = L.use_allowed(purpose, opt)
    say(f"use '{purpose}' opted_in={opt}: {'allowed' if ok_ else 'refused: ' + why}")

# 5 experiment
say(""); say("Stepped-wedge design for card v2.1, 24 depots, 4 steps of 4 weeks (synthetic)")
X = E.sw_schedule(24, 4); P = E.parallel_schedule(24, 5)
p0 = 0.119; m = 371; s2 = p0 * (1 - p0) / m; tau = 0.02
vsw = E.gls_var(X, s2, tau ** 2); vhh = E.hh_var(X, s2, tau ** 2); vpar = E.gls_var(P, s2, tau ** 2)
icc = tau ** 2 / (tau ** 2 + p0 * (1 - p0))
say(f"cluster-period: m {m} flagged proposals, sigma {s2 ** 0.5:.4f}, tau {tau}, individual-level ICC {icc:.4f}, design effect {E.design_effect(m, icc):.2f}")
say(f"stepped wedge: SE {vsw ** 0.5:.4f} (Hussey-Hughes {vhh ** 0.5:.4f}); power for -2.0 points {E.power(-0.02, vsw):.3f}; MDE at 80% {E.mde(vsw):.4f}")
say(f"parallel 12 v 12 over 5 periods: SE {vpar ** 0.5:.4f}; power {E.power(-0.02, vpar):.3f}; MDE {E.mde(vpar):.4f}")
for c in (8, 12, 16, 24, 32):
    Xc = E.sw_schedule(c, 4); v = E.gls_var(Xc, s2, tau ** 2)
    say(f"  {c:2} depots: power {E.power(-0.02, v):.3f}, MDE {E.mde(v):.4f}")
mc = E.monte_carlo(X, p0, -0.02, tau, m, sims=400)
mc0 = E.monte_carlo(X, p0, 0.0, tau, m, sims=400)
mct = E.monte_carlo(X, p0, -0.02, tau, m, trend=-0.004, sims=400)
ramp = [-0.01, -0.02, -0.03, -0.03]
mcr = E.monte_carlo(X, p0, 0.0, tau, m, sims=400, ramp=ramp)
et = [E.twfe_exposure(E.simulate(X, p0, 0.0, tau, m, seed=D.SEED + s, ramp=ramp), X)[1] for s in range(400)]
say(f"Monte Carlo 400: effect -0.020 -> TWFE mean {mc['mean_est']:.4f}, SD {mc['sd_est']:.4f}, rejected {mc['reject']:.1%}")
say(f"Monte Carlo 400: no effect -> TWFE mean {mc0['mean_est']:.4f}, rejected {mc0['reject']:.1%} (nominal 5%)")
say(f"with a secular trend of -0.4 points a period: TWFE mean {mct['mean_est']:.4f}; naive before-after {mct['naive_mean']:.4f}")
true_avg = float(np.mean(ramp))
say(f"effect growing with exposure {ramp}: TWFE mean {mcr['mean_est']:.4f}; exposure-time model mean {np.mean(et):.4f} (SD {np.std(et):.4f}); true equal-weight mean {true_avg:.4f}")
out["experiment"] = {"se_sw": vsw ** 0.5, "se_hh": vhh ** 0.5, "power_sw": E.power(-0.02, vsw), "mde_sw": E.mde(vsw),
                     "se_par": vpar ** 0.5, "power_par": E.power(-0.02, vpar), "mde_par": E.mde(vpar), "icc": icc,
                     "mc": mc, "mc0": mc0, "mct": mct, "mcr": mcr, "et_mean": float(np.mean(et)), "et_sd": float(np.std(et))}
open("outputs/t33_output.txt", "w", encoding="utf-8").write("\n".join(txt) + "\n")
json.dump(out, open("outputs/t33_output.json", "w"), indent=1, default=float)
print("\n".join(txt))
