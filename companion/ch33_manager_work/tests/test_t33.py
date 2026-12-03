import copy, json, math, os, sys
import numpy as np
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import t33_data as D, workload as W, teams as H, capability as C, learning as L, experiment as E
f = D.FS_US

# workload
def test_canvas_week_reconciles_at_span_14():
    w = W.week(14, f)
    non_agent = w["fixed"] + w["people"]
    assert non_agent == pytest.approx(45 * 0.885)
def test_approval_hours_match_simulation_scale():
    assert W.approval_hours(14, f) == pytest.approx(2.115, abs=0.01)   # chapter's simulation: about 2.1 h (127 min)
def test_lognormal_mean():
    assert W.lognormal_mean(10, 0.5) == pytest.approx(11.331, abs=1e-3)
def test_max_span_v2_is_14_and_v1_hides_two_more():
    assert W.max_span(f) == 14 and W.max_span(f, approvals="v1") == 16
def test_delayering_breaks_the_week():
    s = W.span_change(212, 170, 14)
    assert s == pytest.approx(17.4588, abs=1e-3) and W.week(s, f)["total"] > 45
def test_budget_check_passes_while_week_fails():
    s = W.span_change(212, 170, 14)
    assert W.budget_check(s, f)["ok"] and W.week(s, f)["total"] > 45
def test_budget_check_fails_at_span_20():
    assert not W.budget_check(20, f)["ok"]
def test_window_wait_falls_with_more_windows():
    a = W.window_wait(14, 1, 10, 10, 8 / 60, .15, sims=4000); b = W.window_wait(14, 3, 10, 10, 8 / 60, .15, sims=4000)
    assert b["mean_min"] < a["mean_min"] and b["p95_min"] < a["p95_min"]
def test_window_wait_deterministic_with_seed():
    assert W.window_wait(14, 2, 10, 10, 8 / 60, .15, sims=2000) == W.window_wait(14, 2, 10, 10, 8 / 60, .15, sims=2000)
def test_little():
    assert W.little(1.4, 2.0) == pytest.approx(2.8)

# teams
def test_sample_size_5pct():
    assert H.sample_size(0.05) == 59 and H.sample_size(0.10) == 29
def test_detectable_values():
    assert H.detectable(20) == pytest.approx(0.1391, abs=1e-4) and H.detectable(80) == pytest.approx(0.0368, abs=1e-4)
def test_detectable_zero_n():
    assert H.detectable(0) == 1.0
@pytest.mark.parametrize("p,c", [(0, .95), (1, .95), (.05, 1), (.05, 0)])
def test_sample_size_rejects_bad_inputs(p, c):
    with pytest.raises(ValueError):
        H.sample_size(p, c)
def full_bench(): return {"A": 2, "B": 3}
def test_v2_passes_with_bench():
    assert all(v == "" for v in H.check_team(D.STEPS_V2, True, 80, 45, full_bench()).values())
def test_agent_decider_fails_hat1():
    d = copy.deepcopy(D.STEPS_V2); d[3]["actor"] = "agent"
    assert H.check_team(d, True, 80, 45, full_bench())["HAT-1"]
def test_agent_writer_fails_hat2_and_hat3():
    d = copy.deepcopy(D.STEPS_V2); d[5]["actor"] = "agent"
    r = H.check_team(d, True, 80, 45, full_bench()); assert r["HAT-2"] and r["HAT-3"]
def test_no_dispatcher_step():
    d = [s for s in copy.deepcopy(D.STEPS_V2) if s["id"] != "S6"]
    assert H.check_team(d, True, 80, 45, full_bench())["HAT-3"] == "no dispatcher step"
def test_sample_by_decider_fails_hat5():
    d = copy.deepcopy(D.STEPS_V2); d[6]["role"] = "field_supervisor"
    assert "deciders" in H.check_team(d, True, 80, 45, full_bench())["HAT-5"]
def test_small_sample_fails_hat5():
    assert "detects only" in H.check_team(D.STEPS_V2, True, 20, 45, full_bench())["HAT-5"]
def test_practice_floor_hat6():
    assert H.check_team(D.STEPS_V2, True, 80, 6.1, full_bench())["HAT-6"]
def test_thin_bench_hat7():
    assert "TX-7" in H.check_team(D.STEPS_V2, True, 80, 45, {"TX-7": 1, "CO-1": 2})["HAT-7"]
def test_no_stop_hat8():
    d = [s for s in copy.deepcopy(D.STEPS_V2) if not s.get("stop")]
    assert H.check_team(d, True, 80, 45, full_bench())["HAT-8"]
def test_unknown_actor_raises():
    d = copy.deepcopy(D.STEPS_V2); d[0]["actor"] = "bot"
    with pytest.raises(ValueError):
        H.check_team(d, True, 80, 45, full_bench())

# capability
def test_p_uncovered():
    assert C.p_uncovered(2, .12) == pytest.approx(0.0144) and C.uncovered_days(1, .12) == pytest.approx(30)
def test_pipeline_cover():
    assert C.pipeline_cover(14, .2, 3)["p_covered"] == pytest.approx(0.692, abs=1e-3) and C.ready_needed(14, .2) == 5
CAP = {"id": "X", "accountable": ["a"], "holders": ["h"], "tasks": ["t"], "skills": ["s"], "bench": {"S": 2}}
def test_cap_clean():
    assert all(v == "" for v in C.check_capabilities([CAP], {"t"}, {"s"}, .12)["X"].values())
def test_cap_two_owners_matrix():
    c = dict(CAP, accountable=["a", "b"]); assert "a and b" in C.check_capabilities([c], {"t"}, {"s"}, .12)["X"]["CAP-1"]
def test_cap_no_owner():
    c = dict(CAP, accountable=[]); assert C.check_capabilities([c], {"t"}, {"s"}, .12)["X"]["CAP-1"] == "no accountable owner"
def test_cap_task_off_canvas():
    assert "t" in C.check_capabilities([CAP], set(), {"s"}, .12)["X"]["CAP-2"]
def test_cap_agent_only():
    c = dict(CAP, holders=["agent:v"]); assert C.check_capabilities([c], {"t"}, {"s"}, .12)["X"]["CAP-4"]
def test_cap_thin_bench():
    c = dict(CAP, bench={"S": 1}); assert C.check_capabilities([c], {"t"}, {"s"}, .12)["X"]["CAP-5"]
def test_cap_succession():
    c = dict(CAP, critical=True, seats=14, turnover=.2, ready=3)
    assert "5 needed" in C.check_capabilities([c], {"t"}, {"s"}, .12)["X"]["CAP-6"]

# learning
def test_wright_recovers_b():
    t, _ = L.simulate_practice(500, 20, 240, 0.42, 0.2, .5, .95, .25, 1)
    assert L.fit_wright(t)["b"] == pytest.approx(0.42, abs=0.03)
def test_reps_to_target():
    assert L.reps_to_target(240, 0.42, 90) == 11 and L.reps_to_target(240, 0.432, 90) == 10
def test_wilson_bounds():
    lo, hi = L.wilson(988, 1060); assert 0.914 < lo < 0.916 and 0.945 < hi < 0.947
def test_wilson_zero_n():
    assert L.wilson(0, 0) == (0.0, 1.0)
@pytest.mark.parametrize("rec,level", [({"completed": True}, "completed"), ({"inferred": True}, "inferred"),
    ({"observed": True, "marked": [1] * 9 + [0]}, "demonstrated"), ({"marked": [1] * 10}, "none"),
    ({"observed": True, "marked": [1] * 8 + [0, 0]}, "none"), ({"observed": True, "in_work_months": 6}, "in work")])
def test_evidence_levels(rec, level):
    assert L.evidence_level(rec) == level
@pytest.mark.parametrize("purpose", sorted(L.REFUSED))
def test_purpose_guard_refuses(purpose):
    assert L.use_allowed(purpose, True)[0] is False
def test_purpose_guard_opt_in():
    assert not L.use_allowed("readiness for an opted-in panel")[0] and L.use_allowed("readiness for an opted-in panel", True)[0]
def test_purpose_guard_unknown():
    assert "not on the allowed list" in L.use_allowed("bonus modifier", True)[1]

# experiment
def test_schedule_shape():
    X = E.sw_schedule(24, 4); assert X.shape == (24, 5) and list(X.sum(0)) == [0, 6, 12, 18, 24]
def test_schedule_uneven_raises():
    with pytest.raises(ValueError):
        E.sw_schedule(10, 4)
@pytest.mark.parametrize("c", [8, 12, 24])
def test_gls_matches_hussey_hughes(c):
    X = E.sw_schedule(c, 4); s2 = .119 * .881 / 371
    assert E.gls_var(X, s2, .0004) == pytest.approx(E.hh_var(X, s2, .0004), rel=1e-9)
def test_power_and_mde_consistent():
    v = E.gls_var(E.sw_schedule(24, 4), .119 * .881 / 371, .0004)
    assert E.power(E.mde(v), v) == pytest.approx(0.8, abs=1e-6)
def test_stepped_wedge_beats_parallel_here():
    s2 = .119 * .881 / 371
    assert E.gls_var(E.sw_schedule(24, 4), s2, .0004) < E.gls_var(E.parallel_schedule(24, 5), s2, .0004)
def test_design_effect():
    assert E.design_effect(371, 0.0038) == pytest.approx(1 + 370 * 0.0038)
def test_twfe_unbiased_under_trend_naive_biased():
    X = E.sw_schedule(24, 4); r = E.monte_carlo(X, .119, -.02, .02, 371, trend=-.004, sims=120)
    assert abs(r["mean_est"] + .02) < .003 and r["naive_mean"] < -.025
def test_null_rejection_near_nominal():
    r = E.monte_carlo(E.sw_schedule(24, 4), .119, 0, .02, 371, sims=200)
    assert r["reject"] <= 0.09
def test_ramp_biases_twfe_and_exposure_model_recovers():
    X = E.sw_schedule(24, 4); ramp = [-.01, -.02, -.03, -.03]
    tw = E.monte_carlo(X, .119, 0, .02, 371, sims=100, ramp=ramp)["mean_est"]
    et = np.mean([E.twfe_exposure(E.simulate(X, .119, 0, .02, 371, seed=s, ramp=ramp), X)[1] for s in range(100)])
    assert tw > -.012 and abs(et - np.mean(ramp)) < .003
def test_exposure_matrix():
    e = E.exposure(E.sw_schedule(8, 4)); assert list(e[0]) == [-1, 0, 1, 2, 3] and list(e[-1]) == [-1, -1, -1, -1, 0]

# outputs
def test_output_file_matches_rerun():
    o = json.load(open(os.path.join(HERE, "outputs", "t33_output.json")))
    assert o["workload"]["max_span_v2"] == 14 and o["sampling"]["n_5pct"] == 59 and o["learning"]["demonstrated"] == 185
