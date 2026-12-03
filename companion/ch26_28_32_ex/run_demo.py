"""Run the employee-experience flagship end to end on SYNTHETIC data and
write outputs/ex_demo_output.json and outputs/ex_demo_output.txt."""
import json, time
from collections import Counter
import numpy as np
import ex_data as d, psychometrics as ps, nonresponse as nr, disclosure as ds, did, qual_coding as q
import design_rules as dr, evaluate as ev, listening_cycle as lc

out, lines = {}, []
def say(*a):
    lines.append(" ".join(str(x) for x in a))

W = d.make_workforce(); S = d.make_survey(W); R = S["responses"]
say(f"[synthetic] workforce {len(W)}, respondents {len(R)}, response rate {len(R)/len(W):.1%}")
# 1 psychometrics
X5 = ps.matrix(R, d.DEMANDS_ITEMS, ("D4",)); X4 = ps.matrix(R, d.DEMANDS_ITEMS[:4], ("D4",))
out["psych"] = {"alpha5": round(ps.cronbach_alpha(X5), 3), "omega5": round(ps.omega_total(X5), 3),
                "alpha4": round(ps.cronbach_alpha(X4), 3), "omega4": round(ps.omega_total(X4), 3),
                "items": ps.item_report(X5, d.DEMANDS_ITEMS),
                "by_lang": ps.loadings_by_group(R, d.DEMANDS_ITEMS[:4], "lang", ("D4",))}
say("5-item alpha", out["psych"]["alpha5"], "omega", out["psych"]["omega5"], "| 4-item alpha", out["psych"]["alpha4"], "omega", out["psych"]["omega4"])
for it in out["psych"]["items"]:
    say(f"  {it['item']}: r_it={it['r_it']:.3f} alpha_if_deleted={it['alpha_if_deleted']:.3f} loading={it['loading']:.3f} {';'.join(it['flags'])}")
for g, v in out["psych"]["by_lang"].items():
    say(f"  {g}: n={v['n']} alpha={v['alpha']} flagged={v['flagged']} D2 diff={v['diffs']['D2']:+.3f}")
# 2 non-response
rr = nr.response_rates(W, R, ("site", "worker"))
margins = {("site", "worker"): Counter((w["site"], w["worker"]) for w in W), ("grade",): Counter((w["grade"],) for w in W)}
wts = nr.rake(R, margins); x = np.array([d.scale_score(r) for r in R])
out["nonresponse"] = {"rates": {f"{a}/{b}": v for (a, b), v in rr.items()}, "unweighted": round(float(x.mean()), 3),
                      "raked": round(nr.weighted_mean(x, wts), 3), "truth_synthetic_only": round(S["truth_mean"], 3),
                      "deff": round(nr.kish_deff(wts), 3), "n_eff": round(nr.effective_n(wts), 1),
                      "early_late": nr.early_late(R, d.scale_score),
                      "sensitivity": nr.sensitivity(round(nr.weighted_mean(x, wts), 3), len(R) / len(W))}
o = out["nonresponse"]
say(f"demands mean: unweighted {o['unweighted']}, raked {o['raked']}, census truth (knowable only because synthetic) {o['truth_synthetic_only']}; deff {o['deff']}, n_eff {o['n_eff']}")
say("early vs late:", o["early_late"]); say("sensitivity:", o["sensitivity"])
# 3 disclosure
rows = ds.aggregate(R, "team", d.scale_score, parent="site")
out["disclosure"] = {"teams": 48, "shown": sum(r["status"] == "shown" for r in rows),
                     "suppressed_primary": sum(r["status"] == "suppressed: below minimum" for r in rows),
                     "suppressed_complementary": sum(r["status"] == "suppressed: complementary" for r in rows),
                     "pooled_rows": [r for r in rows if r["status"] == "shown: pooled"]}
led = ds.ReleaseLedger(); tok = lambda f: {r["token"] for r in R if f(r)}
out["ledger"] = [led.request("Tilbury, all", tok(lambda r: r["site"] == "Tilbury")),
                 led.request("Tilbury, excluding team T07", tok(lambda r: r["site"] == "Tilbury" and r["team"] != "T07")),
                 led.request("Tilbury frontline", tok(lambda r: r["site"] == "Tilbury" and r["worker"] == "frontline"))]
say("disclosure:", {k: v for k, v in out["disclosure"].items() if k != "pooled_rows"})
for p_ in out["disclosure"]["pooled_rows"]:
    say("  pooled:", p_["parent"], p_["group"], "n", p_["n"], "mean", p_["mean"])
for l_ in out["ledger"]:
    say("  ledger:", l_)
# 4 DiD
for name, par in (("parallel", True), ("trend_break", False)):
    P = d.make_panel(parallel=par)
    es, pl = did.event_study(P), did.placebo(P)
    out[f"did_{name}"] = {"twfe": did.twfe(P), "event": {str(k): v for k, v in es["coef"].items()}, "pretrend_p": es["pretrend_p"],
                          "pretrend_wald": es["pretrend_wald"], "att_gt": {f"{g}{t}": v for (g, t), v in did.group_time_att(P).items()},
                          "placebo": pl, "verdict": did.verdict(es, pl)}
    o = out[f"did_{name}"]
    say(f"DiD [{name}] TWFE {o['twfe']}; pre-trend p={o['pretrend_p']}; placebo {o['placebo']}; {o['verdict']}")
    say("  ATT(g,t):", o["att_gt"])
# 5 qualitative
C = [q.screen(c) for c in q.make_comments(R)]
A = q.audit(C)
out["qual"] = {"comments": len(C), "redacted": sum(c["redacted"] for c in C), "injection_flagged": sum(c["injection"] for c in C),
               "audit": {k: {x: y for x, y in v.items() if x not in ("codes", "tokens")} for k, v in A.items()},
               "themes_audited": q.theme_table(C, A), "themes_proposal_only": q.proposal_only_table(C)}
say(f"comments {len(C)}, redacted {out['qual']['redacted']}, injection flagged {out['qual']['injection_flagged']}")
for k, v in out["qual"]["audit"].items():
    say(f"  {k}: n={v['n']} kappa={v['kappa_humans']} alpha={v['alpha_humans']} proposal coverage={v['proposal_coverage']} agreement={v['proposal_agreement']} {v['status']}")
for row in out["qual"]["themes_audited"]:
    say("  audited:", row)
for g, row in out["qual"]["themes_proposal_only"].items():
    say("  proposal-only:", g, row)
# 6 guard evaluation
out["guard_eval"] = ev.run()
say("guard:", {k: v for k, v in out["guard_eval"].items() if k != "confusion"})
# 7 failure injection on the cycle
F = []
art = {"q": "demands pulse v1", "items": ["D1", "D2", "D3", "D4"]}
c = lc.Cycle("LC-2027-Q1", art, requester="hr.lead", countries=["UK", "DE", "ES", "BR"])
disp = lc.Dispatcher(lc.DISPATCH_KEY); t0 = 1_800_000_000.0
c.move("validate", "service:validator")
F.append(("agent tries to approve privacy", disp.execute(c, "privacy_approve", None, "agent:designer", t0)))
F.append(("requester approves own cycle", disp.execute(c, "privacy_approve", lc.sign_approval(c, "privacy_approve", "hr.lead", "privacy_officer", now=t0), "hr.lead", t0)))
F.append(("privacy officer approves", disp.execute(c, "privacy_approve", lc.sign_approval(c, "privacy_approve", "dpo", "privacy_officer", now=t0), "dpo", t0)))
F.append(("skip consultation where required", disp.execute(c, "consultation_not_required", lc.sign_approval(c, "consultation_not_required", "dpo", "privacy_officer", now=t0), "dpo", t0)))
F.append(("representatives record consultation", disp.execute(c, "record_consultation", lc.sign_approval(c, "record_consultation", "wc.chair", "employee_representative", now=t0), "wc.chair", t0)))
import copy
stale = lc.sign_approval(c, "open_survey", "listening.owner", "listening_owner", now=t0)
c_bypass = copy.deepcopy(c); c_bypass.artefact = {**art, "items": art["items"] + ["D6"]}   # edited outside the workflow
F.append(("questionnaire edited after approval (bypassing edit)", disp.execute(c_bypass, "open_survey", stale, "listening.owner", t0)))
c_edit = copy.deepcopy(c); c_edit.edit_artefact({**art, "items": art["items"] + ["D6"]}, "hr.lead")
F.append(("questionnaire edited through the workflow", {"ok": True, "state": c_edit.state, "note": "back to DRAFT; approvals void"}))
F.append(("expired approval", disp.execute(c, "open_survey", lc.sign_approval(c, "open_survey", "listening.owner", "listening_owner", ttl_s=60, now=t0), "listening.owner", t0 + 120)))
forged = lc.sign_approval(c, "open_survey", "listening.owner", "listening_owner", now=t0); forged["role"] = "listening_owner"; forged["approver"] = "someone.else"
F.append(("tampered approval", disp.execute(c, "open_survey", forged, "listening.owner", t0)))
F.append(("valid approval opens survey", disp.execute(c, "open_survey", lc.sign_approval(c, "open_survey", "listening.owner", "listening_owner", now=t0), "listening.owner", t0)))
F.append(("agent tries to close the survey", disp.execute(c, "close_survey", None, "agent:designer", t0)))
disp.execute(c, "close_survey", None, "service:scheduler", t0); c.move("analyse", "service:stats"); c.move("disclosure_check", "service:disclosure")
F.append(("release without disclosure pass", disp.execute(c, "approve_release", lc.sign_approval(c, "approve_release", "listening.owner", "listening_owner", now=t0), "listening.owner", t0, checks={})))
F.append(("release with disclosure pass", disp.execute(c, "approve_release", lc.sign_approval(c, "approve_release", "listening.owner", "listening_owner", now=t0), "listening.owner", t0, checks={"disclosure_ok": True})))
try:
    lc.Dispatcher(b"wrong")
    F.append(("unauthenticated dispatcher", {"ok": True}))
except PermissionError as e:
    F.append(("unauthenticated dispatcher", {"ok": False, "reason": str(e)}))
bad_q = {"voluntary": True, "min_cell": 10, "items": [
    {"id": "Q1", "type": "agree5", "text": {"en": "I can cope with the demands of my job", "de": "x", "es": "x", "pt": "x"}},
    {"id": "Q2", "type": "agree5", "text": {"en": "Have you been diagnosed with depression?", "de": "x", "es": "x", "pt": "x"}},
    {"id": "Q3", "type": "agree5", "text": {"en": "My manager supports me and my pay is fair", "de": "x", "es": "x"}}]}
F.append(("questionnaire with health item, double-barrel, missing translation", lc.validate_questionnaire(bad_q, ["en", "de", "es", "pt"])))
out["failure_injection"] = [{"case": a, "result": b} for a, b in F]
out["cycle_log"] = c.log; out["dispatched_effects"] = disp.effects
for a, b in F:
    say(f"  inject: {a:<62} -> {b}")
say("final state:", c.state, "| dispatched effects:", [e["effect"] for e in disp.effects])
# 8 baseline economics (SYNTHETIC ASSUMPTIONS, not measurements)
E = {"label": "SYNTHETIC ASSUMPTIONS - modelled, not measured", "comments_per_year": 4 * 1400,
     "manual_minutes_per_comment": 1.5, "double_code_share": 0.20, "adjudication_share_of_double": 0.15,
     "review_minutes_per_assisted_comment": 0.5}
manual = E["comments_per_year"] * E["manual_minutes_per_comment"] / 60
assisted = (E["comments_per_year"] * E["review_minutes_per_assisted_comment"]
            + E["comments_per_year"] * E["double_code_share"] * E["manual_minutes_per_comment"]
            + E["comments_per_year"] * E["double_code_share"] * E["adjudication_share_of_double"] * 3) / 60
E["manual_hours"] = round(manual, 1); E["assisted_with_audit_hours"] = round(assisted, 1)
out["economics"] = E
say("economics (synthetic assumptions):", E)
json.dump(out, open("outputs/ex_demo_output.json", "w"), indent=1, ensure_ascii=False, default=str)
open("outputs/ex_demo_output.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
