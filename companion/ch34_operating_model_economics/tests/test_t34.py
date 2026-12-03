"""Isolated tests for the Chapter 34 additions (synthetic fixtures, seed 20261201; no model is called)."""
import math, os, sys, subprocess
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import t34_data as D
import erlang as ER
import human_route as HR
import ownership as O
import latency as L
import economics as E
import mcda as M
import crosswalk as X

T = D.TARGET_WAIT_MIN / 60


# ---------- Erlang C ----------
def test_mm1_wait_probability_is_utilisation():
    assert ER.erlang_c(1, 0.5) == pytest.approx(0.5)

def test_erlang_c_two_servers_known_value():
    assert ER.erlang_c(2, 1.0) == pytest.approx(1 / 3)

def test_unstable_queue_always_waits():
    assert ER.erlang_c(3, 3.0) == 1.0 and ER.service_level(3, 3.5, 0.3, T) == 0.0

def test_service_level_rises_with_servers():
    sl = [ER.service_level(c, 6.0, 0.3, T) for c in range(7, 15)]
    assert all(b > a for a, b in zip(sl, sl[1:]))

def test_servers_for_is_the_fewest_that_meet_the_standard():
    lam, aht = 30.0, 0.3
    c = ER.servers_for(lam, aht, T, 0.8)
    assert ER.service_level(c, lam * aht, aht, T) >= 0.8 > ER.service_level(c - 1, lam * aht, aht, T)

def test_no_arrivals_needs_no_servers():
    assert ER.servers_for(0.0, 0.3, T, 0.8) == 0

def test_pooling_never_needs_more_servers():
    g = ER.pooling_gain([1.2, 0.4, 3.0, 0.2], 0.3, T, 0.8)
    assert g["pooled"] <= g["separate"] and g["saved"] == g["separate"] - g["pooled"]

def test_pooling_one_queue_gains_nothing():
    g = ER.pooling_gain([2.5], 0.3, T, 0.8)
    assert g["saved"] == 0

def test_halfin_whitt_limit_shape():
    assert ER.halfin_whitt_wait(0.0) == pytest.approx(1.0)
    v = [ER.halfin_whitt_wait(b) for b in (0.25, 0.5, 1.0, 2.0)]
    assert all(b < a for a, b in zip(v, v[1:]))

def test_beta_identity():
    a, c = 9.0, 11
    assert a + ER.beta(c, a) * math.sqrt(a) == pytest.approx(c)

def test_square_root_rule_close_to_exact_for_pooled_load():
    a = 9.0; c = ER.servers_for(a / 0.3, 0.3, T, 0.8)
    assert abs(ER.erlang_c(c, a) - ER.halfin_whitt_wait(ER.beta(c, a))) < 0.06


# ---------- human route ----------
def test_open_hours_are_ten_in_every_region():
    for r in D.REGIONS.values():
        assert sum(HR.is_open(h, r["utc"]) for h in range(24)) == 10

def test_hand_offs_per_year_reconcile():
    for r in D.REGIONS.values():
        per_year = sum(HR.hourly_rate(r, 0.4) for h in range(24) if HR.is_open(h, r["utc"])) * D.WORK_DAYS
        assert per_year == pytest.approx(r["staff"] * D.CONTACTS_PER_EMPLOYEE * 0.6)

def test_every_pool_hour_meets_the_standard():
    for m in D.MODELS:
        for h in range(24):
            for name, lam, aht, unit in HR.pools(m, h):
                c = ER.servers_for(lam, aht, T, D.TARGET_SL)
                assert ER.service_level(c, lam * aht, aht, T) >= D.TARGET_SL

def test_federated_pools_are_the_regions():
    names = {n for h in range(24) for n, *_ in HR.pools("federated", h)}
    assert names == set(D.REGIONS)

def test_centralised_pools_are_hyderabad_only():
    names = {n for h in range(24) for n, *_ in HR.pools("centralised", h)}
    assert names == {"HYD-gen", "HYD-spec"}

def test_hybrid_keeps_specialists_regional():
    names = {n for h in range(24) for n, *_ in HR.pools("hybrid", h)}
    assert names == {"HYD-gen"} | {r + "-spec" for r in D.REGIONS}

def test_central_specialist_cases_take_longer():
    h = 9
    spec = [aht for n, lam, aht, u in HR.pools("centralised", h) if n == "HYD-spec"][0]
    assert spec == pytest.approx(D.AHT_SPEC_MIN / 60 * D.CENTRAL_SPEC_FACTOR)

def test_night_premium_applies_outside_ist_day():
    assert HR.ist_night(20) and not HR.ist_night(6)
    unit_night = [u for n, *_, u in HR.pools("centralised", 20)][0]
    unit_day = [u for n, *_, u in HR.pools("centralised", 6)][0]
    assert unit_night == pytest.approx(unit_day * (1 + D.NIGHT_PREMIUM))

def test_higher_containment_never_needs_more_advisers():
    for m in D.MODELS:
        f = [HR.staffing(m, containment=c)["fte"] for c in (0.2, 0.4, 0.6)]
        assert f[0] >= f[1] >= f[2]

def test_staffing_printed_values():
    assert HR.staffing("federated")["fte"] == pytest.approx(43.6, abs=0.05)
    assert HR.staffing("centralised")["fte"] == pytest.approx(43.0, abs=0.05)
    assert HR.staffing("hybrid")["fte"] == pytest.approx(46.7, abs=0.05)


# ---------- ownership ----------
def test_owner_posts():
    assert O.owner_posts("centralised") == 6 and O.owner_posts("hybrid") == 6 and O.owner_posts("federated") == 22

def test_central_ownership_hours_match_the_chapters_funded_hours():
    assert abs(O.monthly_hours("centralised")["ownership"] - 166) <= 1

def test_federated_variants_equal_usage_pairs():
    assert sum(len(v) for v in O.variants("federated").values()) == sum(len(a["used"]) for a in D.AGENTS.values())

def test_cap_changes_posts():
    assert O.owner_posts("centralised", cap=1) == 11

def test_separation_breaks():
    assert O.separation_breaks("centralised") == {}
    assert O.separation_breaks("hybrid") == {"ME": 1}
    assert sum(O.separation_breaks("federated").values()) == 16

def test_federated_required_holders_formula():
    v = len(O.variants("federated")["CEU"])
    assert O.required_holders("federated", "CEU") == math.ceil(v / 2) + 3

def test_more_eligible_people_remove_breaks():
    R = {k: dict(v, eligible=50) for k, v in D.REGIONS.items()}
    assert O.separation_breaks("federated", regions=R) == {}


# ---------- latency ----------
def test_harmonic_numbers():
    assert L.harmonic(1) == 1 and L.harmonic(6) == pytest.approx(2.45, abs=0.001)

def test_expected_max_matches_simulation():
    assert L.simulate_max(6, 8.0) == pytest.approx(L.expected_max_exp(6, 8.0), rel=0.02)

def test_centralised_fix_is_one_release():
    assert L.days_to_complete("centralised", 6) == D.MU_CENTRAL

def test_hybrid_fix_bounds():
    d = L.days_to_complete("hybrid", 6)
    assert D.MU_CENTRAL < d < D.MU_CENTRAL + L.expected_max_exp(6, D.MU_LOCAL_REVIEW)

def test_drift_only_in_federated():
    assert L.drift_region_days("centralised", 6) == 0 == L.drift_region_days("hybrid", 6)
    assert L.drift_region_days("federated", 6) == pytest.approx(5 * D.MU_REGIONAL)

def test_local_miss_ordering():
    m = {k: L.per_year(k)["local_misses"] for k in D.MODELS}
    assert m["centralised"] > m["hybrid"] > m["federated"]


# ---------- economics ----------
def test_function_cost_adds_up():
    f = E.function_cost()
    assert f["total"] == pytest.approx(sum(f["parts"].values()))
    assert f["per_employee"] == pytest.approx(f["total"] / 38000)

def test_hr_ratio_depends_on_definition():
    f = E.function_cost()
    assert f["ratio_employed"] < f["ratio_with_gcc"] < f["ratio_with_bpo"]
    assert f["ratio_employed"] == pytest.approx(340 / 380)

def test_fixed_layer_scales_inversely():
    c = E.per_employee_curve(1_000_000, 0.0, [400, 40000])
    assert c[0][1] == pytest.approx(100 * c[1][1])

def test_as_is_definition():
    a = E.as_is()
    assert a["parts"]["human route"] == pytest.approx(HR.staffing("federated")["cost"])
    assert a["parts"]["oversight"] == pytest.approx(O.monthly_hours("centralised")["total"] * 12 * D.OVERSIGHT_COST_PER_H)

def test_run_cost_parts_sum():
    for m in D.MODELS:
        r = E.run_cost(m)
        assert r["total"] == pytest.approx(sum(r["parts"].values()))

def test_one_off_parts_sum_and_federated_has_no_dual_running():
    for m in D.MODELS:
        o = E.one_off(m)
        assert o["total"] == pytest.approx(sum(o["parts"].values()))
    assert E.one_off("federated")["parts"]["dual running"] == 0

def test_npv_signs_at_planning_assumption():
    assert E.npv("centralised")["npv"] > 0 and E.npv("hybrid")["npv"] > 0 and E.npv("federated")["npv"] < 0

def test_npv_with_zero_discount_is_simple_sum():
    n = E.npv("hybrid", p={"discount": 0.0})
    assert n["pv_savings"] == pytest.approx(n["annual_modelled_saving"] / 12 * (36 - n["start_month"]))

def test_hybrid_first_goes_negative_between_60_and_65_percent():
    be = E.break_even_containment("hybrid")
    assert 0.60 <= be <= 0.65
    assert E.npv("hybrid", 0.40)["npv"] > 0 > E.npv("hybrid", 0.80)["npv"]

def test_no_crossing_for_centralised_or_federated():
    assert E.break_even_containment("centralised") is None and E.break_even_containment("federated") is None

def test_tornado_sorted_and_no_single_25pc_swing_turns_hybrid_negative():
    t = E.tornado("hybrid")
    mags = [max(abs(a), abs(b)) for _, a, b in t]
    assert mags == sorted(mags, reverse=True)
    base = E.npv("hybrid")["npv"]
    assert all(base + min(a, b) > 0 for _, a, b in t)


def test_two_adverse_swings_together_can_turn_hybrid_negative():
    assert E.npv("hybrid", p={"cost_scale": 0.75, "aht_spec": D.AHT_SPEC_MIN * 1.25})["npv"] < 0


# ---------- comparison ----------
def test_scores_best_is_at_most_one():
    ms = {m: M.measures(m) for m in D.MODELS}
    s = M.scores(ms, M.BASE_W)
    assert max(s.values()) <= 1.0 + 1e-9 and min(s.values()) > 0

def test_measures_spread_one_off_over_three_years():
    m = M.measures("hybrid")
    assert m["annual cost"] == pytest.approx(E.run_cost("hybrid")["total"] + E.one_off("hybrid")["total"] / 3)

def test_dirichlet_weights_sum_to_one():
    import random
    w = M.dirichlet(random.Random(1), {k: 20 * v for k, v in M.BASE_W.items()})
    assert sum(w.values()) == pytest.approx(1.0) and all(v > 0 for v in w.values())

def test_weighted_sum_alone_picks_centralised():
    ms = {m: M.measures(m) for m in D.MODELS}
    assert M.choose(ms, M.BASE_W)[0] == "centralised"

def test_tolerance_screens_out_centralised():
    ms = {m: M.measures(m) for m in D.MODELS}
    assert M.choose(ms, M.BASE_W, M.MAX_MISSES)[0] == "hybrid"

def test_rank_probabilities_are_shares():
    r = M.rank_probabilities(60, max_misses=M.MAX_MISSES)
    assert sum(r["wins"].values()) == pytest.approx(1.0)
    assert r["wins"]["centralised"] == 0.0

def test_miss_threshold_is_consistent():
    thr = M.miss_rate_threshold("centralised")
    p = {"p_miss": {m: thr for m in D.MODELS}}
    assert L.per_year("centralised", p=p)["local_misses"] == pytest.approx(M.MAX_MISSES)

def test_cost_weight_sweep_ends_with_centralised():
    sw = M.cost_weight_sweep(11)
    assert sw[-1][1] == "centralised"
    assert all(a[0] < b[0] for a, b in zip(sw, sw[1:]))


# ---------- crosswalk ----------
def test_crosswalk_has_no_problems():
    assert X.check() == []

def test_decommissioning_is_a_gap():
    assert X.coverage()["GOVERN 1.7"]["status"] == "gap"

def test_partials_are_mapped_subcategories():
    cov = X.coverage()
    assert all(cov[k]["status"] == "partial" and cov[k]["controls"] for k in X.PARTIAL)

def test_every_subcategory_id_appears_in_the_nist_text():
    path = os.path.join(HERE, "..", "..", "sources", "nist100_raw.txt")
    if not os.path.exists(path):
        pytest.skip("NIST AI 100-1 text not present beside the companion")
    txt = " ".join(open(path, encoding="utf-8").read().split())
    assert all(k + ":" in txt for k in X.SUBCATS)


# ---------- reproducibility ----------
def test_run_output_is_reproducible(tmp_path):
    before = open(os.path.join(HERE, "outputs", "t34_output.txt"), encoding="utf-8").read()
    subprocess.run([sys.executable, "run_t34.py"], cwd=HERE, check=True, capture_output=True)
    assert open(os.path.join(HERE, "outputs", "t34_output.txt"), encoding="utf-8").read() == before
