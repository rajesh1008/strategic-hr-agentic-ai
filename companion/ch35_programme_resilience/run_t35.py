"""Print every number the added Chapter 35 sections use (synthetic; no model is called)."""
import json
import t35_data as D
import release as RL
import resilience as RS
import t35_lifecycle as LC
import appeals as AP
import pilot as PI
import assurance as AS
import mcda as M

out, js = [], {}
say = out.append

say("== release pipeline (ka.manager, synthetic)")
d = RL.digest(D.MANIFEST)
other = RL.digest({**D.MANIFEST, "prompt_sha": "9a33e71"})
say(f"   manifest digest {d[:12]}; isolation problems {len(RL.isolation_problems(D.ENVS))}")
recs = D.promotion_records(d, other)
for rel in ("2028.03", "2028.04"):
    probs = RL.promotion_problems(D.MANIFEST, recs[rel], D.OWNERS, D.AGENT_IDENTITIES, D.BUILDERS)
    say(f"   release {rel}: {len(probs)} problems" + "".join(f"\n      {p}" for p in probs))
    js[f"promotion_{rel}"] = probs
dr = RL.drift(D.MANIFEST, D.OBSERVED_PROD)
say("   drift: " + "; ".join(f"{k} manifest {a} running {b}" for k, a, b in dr))
js["drift"] = dr

c = D.CANARY
asn = RL.asn(c["p0"], c["p1"], c["alpha"], c["beta"])
fx = RL.fixed_n(c["p0"], c["p1"], c["alpha"], c["beta"])
lo, hi = RL.sprt_bounds(c["alpha"], c["beta"])
say(f"== canary: SPRT p0 {c['p0']:.0%} p1 {c['p1']:.0%} alpha {c['alpha']} beta {c['beta']}; bounds {lo:.3f} / {hi:.3f}")
say(f"   per graded reply: defect +{RL.llr_step(1, c['p0'], c['p1']):.3f}, clean {RL.llr_step(0, c['p0'], c['p1']):.4f}")
say(f"   Wald expected gradings: {asn['p0']:.0f} if good, {asn['p1']:.0f} if bad; fixed test needs {fx[0]} (fail if more than {fx[1]} defects)")
sims = [RL.simulate(p, c["p0"], c["p1"], c["alpha"], c["beta"]) for p in (0.01, 0.02, 0.04, 0.06)]
for s in sims:
    say(f"   simulated true rate {s['p']:.0%}: stopped {s['stop_share']:.1%}, mean gradings {s['mean_n']:.0f}")
js["canary"] = {"asn": asn, "fixed": fx, "bounds": (lo, hi), "sims": sims}
for share in c["stages"][:2]:
    e = RL.exposure(c["daily_questions"], share, c["graded_per_day"], sims[2]["mean_n"], 0.04)
    say(f"   stage {share:.0%}: a bad release is caught in {e['days']:.1f} days after {e['served']:.0f} replies, about {e['defective']:.0f} defective")
    js[f"exposure_{share}"] = e

say("== recovery targets from harm clocks (assumptions)")
js["targets"] = {}
for k, s in D.SERVICES.items():
    t = RS.recovery_targets(s)
    js["targets"][k] = t
    say(f"   {k} {s['name']:<34} MTD {s['mtd']:>3} h  manual {s['manual']:>2} h  RTO {t['rto_h']:>3} h  "
        f"RPO {s['rpo']:>2} h  export every {s['export_every']:>2} h  {'ok' if t['rpo_ok'] else 'RPO NOT MET'}")
a = RS.serial(D.DEPENDS["S4"].values())
am = RS.with_manual(a, D.MANUAL_AVAIL)
say(f"   S4 automated path {a:.4f} ({(1 - a) * 730:.1f} h a month down); with manual route {am:.5f} ({(1 - am) * 730 * 60:.0f} min a month)")
js["avail"] = {"auto": a, "with_manual": am}
o7 = RS.outage_sim(**D.OUTAGE, rto_h=js["targets"]["S4"]["rto_h"])
o1 = RS.outage_sim(**D.OUTAGE, rto_h=1.0)
say(f"   endpoint outages {D.OUTAGE['rate']:.0f} a year, median {D.OUTAGE['median_min']:.0f} min: longest in a year median {o7['p50_longest_h']:.1f} h, 90th {o7['p90_longest_h']:.1f} h")
say(f"   years with an outage beyond S4's 7 h RTO {o7['p_year_beyond']:.1%}; beyond 1 h {o1['p_year_beyond']:.1%}")
js["outage"] = {"rto7": o7, "rto1": o1}
peak = max(range(24), key=lambda h: RS.surge(h)["extra"])
sg = RS.surge(peak)
say(f"   if AskHartwell stops at {peak:02d}:00 UTC: arrivals {sg['arrivals_before']:.1f} -> {sg['arrivals_after']:.1f} an hour, "
    f"advisers {sg['advisers_before']} -> {sg['advisers_after']} (+{sg['extra']}); reserve {D.RESERVE_ADVISERS}")
work = (sg["arrivals_after"] - sg["arrivals_before"]) * D.AHT_CONTAINED_MIN / 60
slack = sg["advisers_before"] - sg["arrivals_before"] * 18 / 60
bl = RS.backlog(work, slack, o7["p50_longest_h"], D.RESERVE_ADVISERS)
say(f"   without the reserve, a {o7['p50_longest_h']:.1f} h stop leaves {bl['peak']:.1f} adviser-hours of enquiries waiting; "
    f"the reserve clears them in {bl['hours_to_clear'] * 60:.0f} min")
js["surge"] = {"hour": peak, **sg, "work": work, "slack": slack, "backlog": bl}
cr = RS.contingency_result(D.CONTINGENCY_TEST, "2028-07-10")
say("   S1 contingency test 2028-05-23: " + ", ".join(f"{k} {'pass' if v else 'FAIL'}" for k, v in cr.items()))
js["contingency"] = cr

say("== decommissioning: legacy ATS knock-out rules (retired 1 October 2027)")
until, why = LC.retention_until(D.RETIRED)
say(f"   open checks: {', '.join(LC.decommission_open(D.RETIRED))}; keep the trail until {until} ({why})")
js["decommission"] = {"open": LC.decommission_open(D.RETIRED), "until": until.isoformat(), "why": why}

say("== appeals as evaluation metrics: hire-path reconsideration requests, Q1 2028")
m = AP.metrics(D.APPEALS)
for g, v in m.items():
    dec, req, up = D.APPEALS[g]
    say(f"   {g}: {dec:>5} decisions, {req:>3} requests ({v['request_rate']:.1%}), {up} upheld ({v['uphold_share']:.0%}, "
        f"95% {v['uphold_ci'][0]:.0%}-{v['uphold_ci'][1]:.0%}); {v['upheld_per_1000']:.1f} per 1,000 decisions")
cap = AP.capture(D.APPEALS, D.AUDIT)
say(f"   audit {D.AUDIT['errors']} errors in {D.AUDIT['sampled']}: error rate {cap['error_rate']:.1%} "
    f"({cap['error_ci'][0]:.1%}-{cap['error_ci'][1]:.1%}); about {cap['errors_estimated']:.0f} errors, {cap['upheld']} upheld appeals")
say(f"   share of errors that became upheld appeals {cap['share_caught']:.0%} (range {cap['share_caught_range'][0]:.0%}-{cap['share_caught_range'][1]:.0%})")
rule = AP.evaluation_rule(m, AP.outliers(D.APPEALS))
say("   " + "; ".join(rule))
js["appeals"] = {"metrics": m, "capture": cap, "rule": rule}

say("== monitoring plan gaps (MANAGE 4.1 elements)")
gaps = LC.plan_gaps(D.PLAN)
say("   " + "; ".join(f"{k}: {', '.join(v) if v else 'complete'}" for k, v in gaps.items()))
js["plan_gaps"] = gaps
nd = LC.notice_problems(D.NOTICE_DRAFT, D.NOTICE_FACTS)
say(f"   employee notice, first draft: {len(nd)} problems: " + "; ".join(nd))
js["notice_draft"] = nd
np_ = LC.notice_problems(D.NOTICE, D.NOTICE_FACTS)
say(f"   employee notice, as sent: {len(np_)} problems; due by {LC.notice_due('2027-09-03')} under Hartwell's own five-day standard")
js["notice"] = np_

say("== DR-34-02 pilot design (UK and the Netherlands; assumptions)")
thr = M.miss_rate_threshold("centralised")
nc = PI.n_proportion(0.4, 0.03, D.PILOT["design_effect_icc"], D.PILOT["contacts_per_person_in_window"])
nnl = PI.n_proportion(0.4, 0.05)
nm = PI.n_mean(D.PILOT["aht_cv"], 0.10)
say(f"   containment +/-3 points: {nc} contacts; Netherlands alone +/-5 points: {nnl}; handling time +/-10%: {nm} timed cases per type")
uk, nl = PI.weekly_contacts("UK"), PI.weekly_contacts("CEU", 900 / 2000)
say(f"   weekly contacts UK {uk:.0f}, Netherlands {nl:.0f}: Netherlands needs {nnl / nl:.1f} weeks for its own estimate")
ppy = PI.pairs_per_year()
say(f"   live affected (change, region) pairs a year in two regions: {ppy:.1f}; zero misses in a year bounds the rate at {PI.cp_upper(0, round(ppy)):.1%}")
say(f"   centralised threshold {thr:.2%}: zero misses needed in {PI.zero_miss_n(thr)} pairs")
npair = D.PILOT["history_pairs"] + D.PILOT["seeded_pairs"]
pw = {p: PI.power_show_below(npair, p, thr) for p in (0.0, 0.01, 0.02)}
p8 = {p: PI.power_show_below(npair, p, 0.08) for p in (0.02, 0.03)}
say(f"   {npair} replayed pairs: chance to show <= {thr:.2%} if true rate 0%/1%/2%: " + "/".join(f"{v:.0%}" for v in pw.values()))
say(f"   chance to rule out 8% if true rate 2%/3%: " + "/".join(f"{v:.0%}" for v in p8.values()))
dry = PI.dry_run()
say(f"   dry run (simulated, not a result): containment {dry['containment']:.1%} ({dry['ci'][0]:.1%}-{dry['ci'][1]:.1%}), "
    f"{dry['misses']} misses in {dry['pairs']} -> {dry['move']}; {dry['central']} (upper {dry['miss_upper']:.1%})")
js["pilot"] = {"n_contain": nc, "n_nl": nnl, "n_aht": nm, "uk": uk, "nl": nl, "pairs_per_year": ppy,
               "zero_n": PI.zero_miss_n(thr), "threshold": thr, "pairs": npair, "power": pw, "power8": p8, "dry": dry}

say("== assurance: residual risk, sampling, crosswalk")
for r in AS.RISKS:
    x = AS.residual(r)
    say(f"   {x['id']} inherent {x['inherent']:>2} residual {x['residual']:>2} KRI {'BREACHED' if x['kri_breached'] else 'within'}{'  -> forum acts' if x['act'] else ''}")
say(f"   attribute sample, 5% tolerable, 95%: {AS.attribute_n(0.05)} with no deviation allowed, {AS.attribute_n(0.05, allowed=1)} with one")
ac = AS.audit_conclusion(1, 93, 0.05)
say(f"   one deviation in 93: upper {ac['upper']:.3%} -> {'rely' if ac['relies'] else 'do not rely'}")
cov = AS.coverage()
for st in ("mapped", "partial", "gap"):
    ks = [k for k, v in cov.items() if v["status"] == st]
    say(f"   {st:<8} {len(ks):>2}: {', '.join(ks)}")
say(f"   controls {len(AS.CONTROLS)} ({len(AS.T35_CONTROLS)} added); crosswalk problems {len(AS.check())}")
js["crosswalk"] = {k: v["status"] for k, v in cov.items()}

open("outputs/t35_output.txt", "w").write("\n".join(out) + "\n")
json.dump(js, open("outputs/t35_output.json", "w"), indent=1, default=str)
print("\n".join(out))
