"""Isolated tests for the Chapter 35 additions (synthetic fixtures, seed 20261201; no model is called)."""
import math, os, re, sys, random, datetime as dt
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import t35_data as D
import release as RL
import resilience as RS
import t35_lifecycle as LC
import appeals as AP
import pilot as PI
import assurance as AS
import crosswalk as X34
import mcda as M

SRC = os.path.join(HERE, "..", "..", "sources")
C = D.CANARY


# ---------- release pipeline ----------
def test_digest_is_order_independent_and_sensitive():
    a = RL.digest({"a": 1, "b": {"c": 2}})
    assert a == RL.digest({"b": {"c": 2}, "a": 1})
    assert a != RL.digest({"a": 1, "b": {"c": 3}})

def test_fixture_environments_are_isolated():
    assert RL.isolation_problems(D.ENVS) == []

def test_live_data_in_staging_is_caught():
    envs = [dict(e) for e in D.ENVS]; envs[1]["data"] = "live"
    assert any(p.startswith("ISO-1 staging") for p in RL.isolation_problems(envs))

def test_shared_secrets_and_upward_write_are_caught():
    envs = [dict(e) for e in D.ENVS]; envs[1]["secrets"] = "kv-prod"; envs[1]["can_reach"] = ["staging", "prod"]
    probs = RL.isolation_problems(envs)
    assert any(p.startswith("ISO-2") for p in probs) and any(p.startswith("ISO-3 staging") for p in probs)

def test_shadow_output_must_go_to_reviewers():
    envs = [dict(e) for e in D.ENVS]; envs[2]["output_to"] = "users"
    assert "ISO-4 shadow: output reaches someone other than reviewers" in RL.isolation_problems(envs)

def test_wording_release_fails_four_promotion_checks():
    d = RL.digest(D.MANIFEST)
    recs = D.promotion_records(d, RL.digest({**D.MANIFEST, "prompt_sha": "9a33e71"}))
    probs = RL.promotion_problems(D.MANIFEST, recs["2028.03"], D.OWNERS, D.AGENT_IDENTITIES, D.BUILDERS)
    assert [p[:4] for p in probs] == ["PR-1", "PR-3", "PR-4", "PR-5"]

def test_owner_approved_release_passes():
    d = RL.digest(D.MANIFEST)
    recs = D.promotion_records(d, d)
    assert RL.promotion_problems(D.MANIFEST, recs["2028.04"], D.OWNERS, D.AGENT_IDENTITIES, D.BUILDERS) == []

def test_agent_identity_cannot_dispatch_and_model_must_match():
    d = RL.digest(D.MANIFEST)
    rec = D.promotion_records(d, d)["2028.04"]
    rec[-1] = {**rec[-1], "dispatcher": "svc-ka-manager", "model_id": "other"}
    probs = RL.promotion_problems(D.MANIFEST, rec, D.OWNERS, D.AGENT_IDENTITIES, D.BUILDERS)
    assert any(p.startswith("PR-5") for p in probs) and any(p.startswith("PR-6") for p in probs)

def test_drift_finds_the_german_flag_only():
    assert RL.drift(D.MANIFEST, D.OBSERVED_PROD) == [("flags.band_tool_enabled.DE", False, True)]

# ---------- sequential canary ----------
def test_sprt_bounds_match_wald():
    lo, hi = RL.sprt_bounds(0.05, 0.10)
    assert lo == pytest.approx(math.log(0.10 / 0.95)) and hi == pytest.approx(math.log(0.90 / 0.05))

def test_four_defects_in_a_row_stop_the_canary():
    res, n, _ = RL.sprt([1, 1, 1, 1], C["p0"], C["p1"], C["alpha"], C["beta"])
    assert res.startswith("stop") and n == 3

def test_clean_run_passes_after_74_gradings():
    res, n, _ = RL.sprt([0] * 500, C["p0"], C["p1"], C["alpha"], C["beta"])
    lo, _ = RL.sprt_bounds(C["alpha"], C["beta"])
    assert res.startswith("pass") and n == math.ceil(lo / RL.llr_step(0, C["p0"], C["p1"])) == 74

def test_wald_expected_sizes():
    a = RL.asn(C["p0"], C["p1"], C["alpha"], C["beta"])
    assert a["p0"] == pytest.approx(120.1, abs=0.2) and a["p1"] == pytest.approx(91.7, abs=0.2)

def test_fixed_test_meets_both_error_rates_and_is_minimal():
    n, c = RL.fixed_n(C["p0"], C["p1"], C["alpha"], C["beta"])
    assert 1 - RL.binom_cdf(c, n, C["p0"]) <= C["alpha"] and RL.binom_cdf(c, n, C["p1"]) <= C["beta"]
    assert RL.fixed_n(C["p0"], C["p1"], C["alpha"], C["beta"], nmax=n) is None

def test_simulated_error_rates_near_nominal():
    good = RL.simulate(0.01, C["p0"], C["p1"], C["alpha"], C["beta"], reps=3000)
    bad = RL.simulate(0.04, C["p0"], C["p1"], C["alpha"], C["beta"], reps=3000)
    assert good["stop_share"] < 0.06 and bad["stop_share"] > 0.86
    assert good["mean_n"] < 198 and bad["mean_n"] < 198

def test_grading_capacity_not_traffic_sets_decision_speed():
    e5 = RL.exposure(900, 0.05, 40, 110, 0.04); e25 = RL.exposure(900, 0.25, 40, 110, 0.04)
    assert e5["days"] == pytest.approx(e25["days"]) and e25["defective"] == pytest.approx(5 * e5["defective"])

# ---------- resilience ----------
def test_rto_is_harm_clock_minus_manual_time():
    for s in D.SERVICES.values():
        assert RS.recovery_targets(s)["rto_h"] == s["mtd"] - s["manual"]

def test_only_askhartwell_misses_its_rpo():
    bad = [k for k, s in D.SERVICES.items() if not RS.recovery_targets(s)["rpo_ok"]]
    assert bad == ["S4"]

def test_manual_route_in_parallel_beats_any_component():
    a = RS.serial(D.DEPENDS["S4"].values())
    assert a == pytest.approx(0.995 * 0.999 * 0.998 * 0.998)
    assert RS.with_manual(a, D.MANUAL_AVAIL) == pytest.approx(1 - (1 - a) * 0.03)

def test_outage_sim_is_seeded_and_monotone_in_rto():
    a = RS.outage_sim(**D.OUTAGE, rto_h=7, years=3000); b = RS.outage_sim(**D.OUTAGE, rto_h=7, years=3000)
    c = RS.outage_sim(**D.OUTAGE, rto_h=1, years=3000)
    assert a == b and c["p_year_beyond"] > a["p_year_beyond"]

def test_outage_sim_matches_closed_form_for_longest_outage():
    # P(no outage beyond h in a year) = exp(-rate * P(duration > h)) for a Poisson process
    from statistics import NormalDist
    rate, med, sig = D.OUTAGE["rate"], D.OUTAGE["median_min"], D.OUTAGE["sigma"]
    p_long = 1 - NormalDist(math.log(med), sig).cdf(math.log(7 * 60))
    expect = 1 - math.exp(-rate * p_long)
    assert RS.outage_sim(rate, med, sig, 7, years=20000)["p_year_beyond"] == pytest.approx(expect, abs=0.01)

def test_stopping_the_agent_never_reduces_staffing():
    for h in range(24):
        s = RS.surge(h)
        assert s["advisers_after"] >= s["advisers_before"] and s["arrivals_after"] >= s["arrivals_before"]

def test_full_containment_loss_at_zero_containment_adds_nothing():
    s = RS.surge(15, containment=0.0)
    assert s["extra"] == 0

def test_backlog_fluid_model():
    assert RS.backlog(3.0, 1.0, 2.0, 4.0) == {"peak": 4.0, "hours_to_clear": 1.0}
    assert RS.backlog(1.0, 2.0, 5.0, 4.0)["peak"] == 0.0

def test_contingency_test_expires_after_a_year():
    assert RS.contingency_result(D.CONTINGENCY_TEST, "2028-07-10")["SC-6"]
    assert not RS.contingency_result(D.CONTINGENCY_TEST, "2029-05-23")["SC-6"]

def test_slow_switch_fails_sc1():
    t = {**D.CONTINGENCY_TEST, "switch_h": 4.5}
    assert not RS.contingency_result(t, "2028-07-10")["SC-1"]

# ---------- decommissioning, monitoring plan, notices ----------
def test_retention_binding_reason():
    until, why = LC.retention_until(D.RETIRED)
    assert until == dt.date(2030, 9, 30) and why.startswith("policy period")
    until2, why2 = LC.retention_until({**D.RETIRED, "policy_years": 0, "open_appeals_close": "2027-11-30"})
    assert why2.startswith("EU AI Act Art 26(6)") and until2 == dt.date(2027, 10, 1) + dt.timedelta(days=183)

def test_legal_hold_wins_when_later():
    until, why = LC.retention_until({**D.RETIRED, "legal_hold_end": "2031-01-31"})
    assert why == "legal hold" and until == dt.date(2031, 1, 31)

def test_leap_day_retention():
    assert LC.add_years(dt.date(2028, 2, 29), 3) == dt.date(2031, 2, 28)

def test_open_decommissioning_checks():
    assert LC.decommission_open(D.RETIRED) == ["DC-4", "DC-6", "DC-9"]

def test_plan_gaps_by_service():
    g = LC.plan_gaps(D.PLAN)
    assert g["S2"] == [] and g["S3"] == ["user_input", "appeal_override"] and sum(map(len, g.values())) == 7

def test_first_draft_notice_fails_and_sent_notice_passes():
    assert len(LC.notice_problems(D.NOTICE_DRAFT, D.NOTICE_FACTS)) == 12
    assert LC.notice_problems(D.NOTICE, D.NOTICE_FACTS) == []

def test_notice_due_skips_weekends():
    assert LC.notice_due("2027-09-03") == "2027-09-10"     # Friday to the next Friday

# ---------- appeals ----------
def test_wilson_known_value():
    lo, hi = AP.wilson(3, 9)
    assert lo == pytest.approx(0.1206, abs=1e-4) and hi == pytest.approx(0.6458, abs=1e-4)

def test_only_the_netherlands_is_flagged():
    assert AP.outliers(D.APPEALS) == ["NL"]
    assert [r[:4] for r in AP.evaluation_rule(AP.metrics(D.APPEALS), ["NL"])] == ["AP-1", "AP-2"]

def test_appeals_catch_a_small_share_of_errors():
    cap = AP.capture(D.APPEALS, D.AUDIT)
    assert cap["upheld"] == 16 and cap["share_caught"] == pytest.approx(16 / 7590 / 0.03)
    assert cap["share_caught_range"][1] < 0.25

# ---------- pilot ----------
def test_sample_sizes():
    assert PI.n_proportion(0.4, 0.05) == 369 and PI.n_mean(0.8, 0.10) == 246
    assert PI.n_proportion(0.4, 0.03, 0.05, 1.2) == 1035

def test_rule_of_three_and_exact_zero_bound():
    assert PI.zero_miss_n(0.03) == 99
    assert PI.cp_upper(0, 61) == pytest.approx(1 - 0.05 ** (1 / 61), abs=1e-9)

def test_threshold_comes_from_chapter_34():
    assert M.miss_rate_threshold("centralised") == pytest.approx(0.0327, abs=1e-3)
    assert PI.zero_miss_n(M.miss_rate_threshold("centralised")) == 90

def test_live_changes_are_too_few_to_measure():
    assert PI.pairs_per_year() == pytest.approx(16.8)
    assert PI.cp_upper(0, 17) > 0.16

def test_power_to_show_low_miss_rate_is_poor():
    thr = M.miss_rate_threshold("centralised")
    assert PI.power_show_below(101, 0.0, thr) == 1.0
    assert PI.power_show_below(101, 0.02, thr) < 0.2

def test_dry_run_is_reproducible_and_rule_fires():
    a, b = PI.dry_run(), PI.dry_run()
    assert a == b and a["move"] == "start the hybrid move" and a["central"].startswith("centralised stays")

def test_rule_at_high_containment_says_do_not_move():
    assert PI.decide(0.72, 0.78, 0, 101)["move"].startswith("do not move")

# ---------- assurance ----------
def test_attribute_sample_sizes():
    assert AS.attribute_n(0.05) == 59 and AS.attribute_n(0.05, allowed=1) == 93 and AS.attribute_n(0.10) == 29

def test_breached_indicator_cancels_control_credit():
    r = AS.residual(("X", "x", 4, 4, 2, "k", 5, 1))
    assert r["kri_breached"] and r["residual"] == 16 and r["act"]

def test_four_risks_need_the_forum():
    assert [AS.residual(r)["id"] for r in AS.RISKS if AS.residual(r)["act"]] == ["RR-2", "RR-3", "RR-4", "RR-6"]

def test_board_page_binding():
    recs = {"PB-1": 9, "HO-2": 2}
    lines = [dict(source="PB-1", value=9, kind="synthetic"), dict(source="HO-2", value=3, kind="measured"),
             dict(source=None, value=1, kind="modelled"), dict(source="PB-1", value=9, kind="")]
    probs = AS.board_problems(lines, recs)
    assert [p[:4] for p in probs] == ["BP-3", "BP-1", "BP-4"]

def test_crosswalk_keeps_chapter_34_rows_and_closes_gap():
    assert set(X34.CONTROLS) <= set(AS.CONTROLS) and AS.check() == []
    before, after = X34.coverage(), AS.coverage()
    assert before["GOVERN 1.7"]["status"] == "gap" and after["GOVERN 1.7"]["status"] == "mapped"
    assert sorted(k for k, v in after.items() if v["status"] == "partial") == ["MANAGE 4.3", "MEASURE 2.7"]
    assert not any(v["status"] == "gap" for v in after.values())

def test_no_control_claims_operating_evidence():
    assert set(AS.EVIDENCE.values()) <= {"designed", "synthetic test"}

# ---------- sources ----------
def _words(s, keep_breaks=False):
    s = s.replace("\u2019", "'")
    if keep_breaks:   # keep a trailing hyphen where a word was broken across a line (PDF columns interleave)
        return re.findall(r"[a-z0-9]+-(?=\s)|[a-z0-9]+", s.lower())
    return re.findall(r"[a-z0-9]+", s.lower())

def _in_order(quote, text, window=120):
    """Every word of the quote appears in order; a word broken by a hyphen may have the other
    column's words between its halves, as happens when two PDF columns interleave."""
    q, t = _words(quote), _words(text, keep_breaks=True)
    for s0 in [i for i, w in enumerate(t) if w == q[0]]:
        j, i = 1, s0 + 1
        while j < len(q) and i < min(len(t), s0 + window):
            w = t[i]
            if w == q[j]:
                j += 1
            elif w.endswith("-") and q[j].startswith(w[:-1]):
                rest = q[j][len(w) - 1:]
                k = next((k for k in range(i + 1, min(len(t), i + 8)) if t[k] == rest), None)
                if k is not None:
                    j += 1; i = k
            i += 1
        if j == len(q):
            return True
    return False

NIST_QUOTES = {
    "GOVERN 1.7": "Processes and procedures are in place for decommissioning and phasing out AI systems safely and in a manner that does not increase risks or decrease the organization's trustworthiness.",
    "GOVERN 6.2": "Contingency processes are in place to handle failures or incidents in third-party data or AI systems deemed to be high-risk.",
    "MEASURE 3.3": "Feedback processes for end users and impacted communities to report problems and appeal system outcomes are established and integrated into AI system evaluation metrics.",
    "MANAGE 4.1": "Post-deployment AI system monitoring plans are implemented, including mechanisms for capturing and evaluating input from users and other relevant AI actors, appeal and override, decommissioning, incident response, recovery, and change management.",
    "MANAGE 4.3": "Incidents and errors are communicated to relevant AI actors, including affected communities. Processes for tracking, responding to, and recovering from incidents and errors are followed and documented.",
    "MANAGE 2.3": "Procedures are followed to respond to and recover from a previously unknown risk when it is identified.",
    "MEASURE 2.7": "AI system security and resilience – as identified in the MAP function – are evaluated and documented.",
}

@pytest.mark.parametrize("sc", list(NIST_QUOTES))
def test_nist_quotes_found_in_order(sc):
    text = open(os.path.join(SRC, "nist100.txt"), encoding="utf-8").read()
    i = text.find(sc + ":")
    assert i >= 0 and _in_order(sc + " " + NIST_QUOTES[sc], text[i:i + 2500], window=160)

def test_art26_paragraphs_quoted_from_saved_text():
    t = open(os.path.join(SRC, "aiact_art26_servicedesk.md"), encoding="utf-8").read()
    assert "of at least six months, unless provided otherwise in applicable Union or national law" in t
    assert "and shall suspend the use of that system" in t
    assert "deployers who are employers shall inform workers’ representatives and the affected workers" in t

def test_sp800_34_rto_definition():
    t = " ".join(open(os.path.join(SRC, "sp800-34r1.txt"), encoding="utf-8").read().split())
    assert "RTO defines the maximum amount of time that a system resource can remain unavailable before there is an unacceptable impact" in t
    assert "Unlike RTO, RPO is not considered as part of MTD." in t
