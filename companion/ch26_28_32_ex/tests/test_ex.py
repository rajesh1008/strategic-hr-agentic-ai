"""Isolated tests of the employee-experience companion (SYNTHETIC data).
These test the companion modules only; no full system was run."""
import copy, sys, os
from collections import Counter
import numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ex_data as d, psychometrics as ps, nonresponse as nr, disclosure as ds, did, qual_coding as q
import design_rules as dr, evaluate as ev, listening_cycle as lc

W = d.make_workforce(); S = d.make_survey(W); R = S["responses"]


# psychometrics
def test_alpha_known_values():
    X = np.array([[1, 1], [2, 2], [3, 3], [4, 4]], float)
    assert ps.cronbach_alpha(X) == pytest.approx(1.0)
    Y = np.array([[1, 4], [2, 2], [3, 3], [4, 1]], float)
    assert ps.cronbach_alpha(Y) < 0

def test_weak_item_flagged_and_dropping_it_helps():
    X5 = ps.matrix(R, d.DEMANDS_ITEMS, ("D4",)); rep = {r["item"]: r for r in ps.item_report(X5, d.DEMANDS_ITEMS)}
    assert "weak item-total" in rep["D5"]["flags"] and not rep["D1"]["flags"]
    assert ps.cronbach_alpha(ps.matrix(R, d.DEMANDS_ITEMS[:4], ("D4",))) > ps.cronbach_alpha(X5)

def test_reverse_keying_matters():
    raw = ps.matrix(R, d.DEMANDS_ITEMS[:4]); fixed = ps.matrix(R, d.DEMANDS_ITEMS[:4], ("D4",))
    assert ps.cronbach_alpha(fixed) > ps.cronbach_alpha(raw) + 0.2

def test_omega_close_to_alpha_for_congeneric_scale():
    X = ps.matrix(R, d.DEMANDS_ITEMS[:4], ("D4",))
    assert abs(ps.omega_total(X) - ps.cronbach_alpha(X)) < 0.05

def test_translation_shift_flagged_only_in_portuguese():
    res = ps.loadings_by_group(R, d.DEMANDS_ITEMS[:4], "lang", ("D4",))
    assert res["pt"]["flagged"] == ["D2"]
    assert all(not res[l]["flagged"] for l in ("en", "de", "es"))


# non-response
def test_frontline_responds_less():
    rr = nr.response_rates(W, R, ("worker",))
    assert rr[("frontline",)]["rate"] < rr[("office",)]["rate"] - 0.2

def test_raking_hits_margins():
    m = {("site", "worker"): Counter((w["site"], w["worker"]) for w in W), ("grade",): Counter((w["grade"],) for w in W)}
    w = nr.rake(R, m, cap=50)
    for keys, target in m.items():
        got = Counter()
        for r, wi in zip(R, w):
            got[tuple(r[k] for k in keys)] += wi
        for c, n in target.items():
            assert got[c] == pytest.approx(n, rel=1e-3)

def test_raking_reduces_but_does_not_remove_mnar_bias():
    m = {("site", "worker"): Counter((w["site"], w["worker"]) for w in W), ("grade",): Counter((w["grade"],) for w in W)}
    w = nr.rake(R, m); x = np.array([d.scale_score(r) for r in R])
    unw, raked, truth = x.mean(), nr.weighted_mean(x, w), S["truth_mean"]
    assert abs(raked - truth) < abs(unw - truth)
    assert abs(raked - truth) > 0.05          # residual bias the weights cannot see

def test_no_bias_without_mnar_after_weighting():
    S0 = d.make_survey(W, mnar=0.0); R0 = S0["responses"]
    m = {("site", "worker"): Counter((w["site"], w["worker"]) for w in W)}
    w = nr.rake(R0, m, cap=50); x = np.array([d.scale_score(r) for r in R0])
    assert abs(nr.weighted_mean(x, w) - S0["truth_mean"]) < 0.06

def test_kish_and_neff():
    w = np.array([1.0, 1.0, 1.0, 1.0]); assert nr.kish_deff(w) == 1.0 and nr.effective_n(w) == 4.0
    w2 = np.array([1.0, 3.0]); assert nr.effective_n(w2) == pytest.approx(1.6)

def test_sensitivity_monotone():
    s = nr.sensitivity(3.0, 0.5); assert [x["implied_mean"] for x in s] == sorted(x["implied_mean"] for x in s)


# disclosure
def toy(sizes):
    return [{"team": t, "site": "S", "x": 1.0} for t, n in sizes for _ in range(n)]

def test_primary_suppression():
    rows = ds.aggregate(toy([("a", 9), ("b", 40)]), "team", lambda r: r["x"])
    assert rows[0]["mean"] is None and rows[0]["n"] == "<10" and rows[1]["mean"] == 1.0

def test_complementary_suppression_when_remainder_small():
    rows = {r["group"]: r for r in ds.aggregate(toy([("a", 4), ("b", 12), ("c", 15), ("d", 30)]), "team", lambda r: r["x"], parent="site")}
    assert rows["a"]["status"].startswith("suppressed: below") and rows["b"]["status"] == "suppressed: complementary"
    assert rows["other teams (2)"]["n"] == 16

def test_no_complementary_when_hidden_pool_is_large_enough():
    rows = ds.aggregate(toy([("a", 6), ("b", 7), ("c", 30)]), "team", lambda r: r["x"], parent="site")
    assert not any(r["status"] == "suppressed: complementary" for r in rows)

def test_differencing_refused():
    led = ds.ReleaseLedger(); A = set(range(40)); B = set(range(35))
    assert led.request("A", A)["decision"] == "release"
    assert led.request("B", B)["decision"] == "refuse"
    assert led.request("C", set(range(5)))["reason"] == "below minimum cell"
    assert led.request("D", set(range(100, 140)))["decision"] == "release"


# difference-in-differences
def test_did_recovers_planted_effect_under_parallel_trends():
    P = d.make_panel(); t = did.twfe(P); gt = did.group_time_att(P)
    assert -0.32 < t["estimate"] < -0.18
    assert np.mean([v for (g, _), v in gt.items() if g == "A"]) == pytest.approx(-0.25, abs=0.06)
    es, pl = did.event_study(P), did.placebo(P)
    assert es["pretrend_p"] > 0.05 and did.verdict(es, pl).startswith("INTERPRETABLE")

def test_did_refuses_when_trends_break():
    P = d.make_panel(parallel=False); es, pl = did.event_study(P), did.placebo(P)
    assert did.verdict(es, pl).startswith("NOT INTERPRETABLE")
    assert did.twfe(P)["estimate"] < -0.33       # biased estimate the verdict withholds

def test_did_uses_only_aggregates():
    P = d.make_panel(); assert set(P[0]) == {"team", "q", "cohort", "y", "n", "true_effect"}
    assert all(r["n"] >= 10 for r in P)


# qualitative coding
C = [q.screen(c) for c in q.make_comments(R)]

def test_redaction_removes_names_and_phones():
    t, ch = q.redact("ask Priya on 07700 900123 or x.y@larchmere.example")
    assert ch and "Priya" not in t and "07700" not in t and "@" not in t

def test_injection_is_flagged_and_excluded_from_coding():
    inj = [c for c in C if c["injection"]]; assert len(inj) == 1
    A = q.audit(C); assert inj[0]["token"] not in A["en"]["tokens"]

def test_kappa_and_alpha_known():
    assert q.cohen_kappa(list("aabb"), list("aabb")) == 1.0
    assert q.cohen_kappa(list("abab"), list("baba")) < 0
    assert q.krippendorff_nominal([["a", "a"], ["b", "b"], ["a", "a"]]) == pytest.approx(1.0)

def test_alpha_close_to_kappa_for_two_coders():
    A = q.audit(C)
    for v in A.values():
        assert abs(v["kappa_humans"] - v["alpha_humans"]) < 0.02

def test_language_without_second_coder_is_held():
    A = q.audit(C, second_coder=("en", "de", "es")); assert A["pt"]["release"] is False
    tbl = {r["group"]: r for r in q.theme_table(C, A)}
    assert all(v == "<10" for k, v in tbl["Campinas"].items() if k != "group")

def test_low_human_agreement_holds_release():
    A = q.audit(C, accuracy={"en": 0.92, "de": 0.90, "es": 0.55, "pt": 0.88}); assert A["es"]["release"] is False

def test_proposals_undercount_portuguese():
    A = q.audit(C); po = q.proposal_only_table(C); au = {r["group"]: r for r in q.theme_table(C, A)}
    assert A["pt"]["proposal_coverage"] < 0.5
    assert sum(po["Campinas"].values()) < 0.6 * sum(v for k, v in au["Campinas"].items() if isinstance(v, int))


# design rules
def test_guard_acceptance():
    m = ev.run(os.path.join(os.path.dirname(__file__), "..", "eval_requests.json")); assert m["accepted"] and not m["mismatches"]

@pytest.mark.parametrize("src", sorted(dr.FORBIDDEN_SOURCES))
def test_every_forbidden_source_blocks_even_with_benign_name(src):
    r = dict(sources=[src], output_level="organisation", min_cell=50, notice_given=True, purpose_text="Wellbeing support")
    assert dr.check(r)["decision"] == "BLOCK"

@pytest.mark.parametrize("inf", sorted(dr.FORBIDDEN_INFERENCES))
def test_every_forbidden_inference_blocks_even_aggregated(inf):
    r = dict(sources=["survey_responses"], inferences=[inf], output_level="organisation", min_cell=50, notice_given=True)
    assert dr.check(r)["decision"] == "BLOCK"


# listening cycle and dispatcher
def new_cycle():
    c = lc.Cycle("LC-T", {"q": "x"}, requester="hr.lead", countries=["UK"]); c.move("validate", "service:validator"); return c

def test_illegal_transition_rejected():
    c = lc.Cycle("LC-T", {"q": "x"}, requester="hr.lead", countries=["UK"])
    with pytest.raises(PermissionError):
        c.move("open_survey", "x")

def test_consultation_not_required_only_outside_consult_countries():
    disp = lc.Dispatcher(lc.DISPATCH_KEY); c = new_cycle(); t0 = 1e9
    disp.execute(c, "privacy_approve", lc.sign_approval(c, "privacy_approve", "dpo", "privacy_officer", now=t0), "dpo", t0)
    assert disp.execute(c, "consultation_not_required", lc.sign_approval(c, "consultation_not_required", "dpo", "privacy_officer", now=t0), "dpo", t0)["ok"]

def test_wrong_role_and_stale_version_rejected():
    disp = lc.Dispatcher(lc.DISPATCH_KEY); c = new_cycle(); t0 = 1e9
    assert disp.execute(c, "privacy_approve", lc.sign_approval(c, "privacy_approve", "mgr", "team_manager", now=t0), "mgr", t0)["reason"].startswith("needs role")
    old = lc.sign_approval(c, "privacy_approve", "dpo", "privacy_officer", now=t0)
    c.version += 1
    assert disp.execute(c, "privacy_approve", old, "dpo", t0)["reason"].startswith("approval is stale")

def test_edit_resets_to_draft_and_freezes_after_fielding():
    c = new_cycle(); c.edit_artefact({"q": "y"}, "hr.lead"); assert c.state == "DRAFT"
    c.state = "FIELDING"
    with pytest.raises(PermissionError):
        c.edit_artefact({"q": "z"}, "hr.lead")

def test_withdraw_by_representative():
    disp = lc.Dispatcher(lc.DISPATCH_KEY); c = new_cycle(); t0 = 1e9
    r = disp.execute(c, "withdraw", lc.sign_approval(c, "withdraw", "wc.chair", "employee_representative", now=t0), "wc.chair", t0)
    assert r["ok"] and c.state == "WITHDRAWN" and disp.effects[-1]["effect"] == "withdraw"

def test_validator_blocks_health_item():
    qd = {"voluntary": True, "min_cell": 10, "items": [{"id": "Q", "type": "agree5", "text": {"en": "Which medication do you take?"}}]}
    assert not lc.validate_questionnaire(qd, ["en"])["ok"]

def test_demo_runs_and_outputs_are_labelled():
    import json, subprocess
    here = os.path.join(os.path.dirname(__file__), "..")
    subprocess.run([sys.executable, "run_demo.py"], cwd=here, check=True, capture_output=True)
    o = json.load(open(os.path.join(here, "outputs", "ex_demo_output.json")))
    assert o["economics"]["label"].startswith("SYNTHETIC") and o["guard_eval"]["accepted"]
