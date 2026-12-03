"""Tests for R66 Advanced Quantitative Extensions (Competing Risks, Repeated MC, Comp Budget LP)."""

from advanced_quant_extensions import (
    competing_risks_cif,
    optimise_compensation_merit_budget,
    repeated_uplift_mc_coverage,
)


def test_competing_risks_cif_sum_and_naive_km_overestimation():
    # 10 synthetic spells: mix of voluntary (1), involuntary (2), and censored (0)
    times = [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    events = [2, 2, 1, 0, 2, 1, 0, 1, 0, 1]
    res = competing_risks_cif(times, events)
    # Probability conservation: CIF_vol + CIF_inv + S_overall == 1.0
    assert abs((res["final_cif_voluntary"] + res["final_cif_involuntary"] + res["final_overall_survival"]) - 1.0) < 1e-5
    # Naive 1 - KM treating involuntary exits as censored strictly overestimates voluntary incidence
    assert res["overestimation_bias_of_naive_km"] > 0.0


def test_repeated_uplift_mc_coverage_near_nominal():
    res = repeated_uplift_mc_coverage(n_reps=200, n_per_rep=1000, true_tau=0.06, seed=20261203)
    assert abs(res["bias"]) < 0.01
    assert 0.90 <= res["empirical_95_ci_coverage"] <= 0.99


def test_comp_budget_lp_feasible_and_infeasible_floor_detection():
    groups = [
        {"name": "Equal_Pay_Remediation", "utility_per_dollar": 3.0, "min_floor_usd": 120000, "max_cap_usd": 200000},
        {"name": "Compression_Floor_Eng", "utility_per_dollar": 2.2, "min_floor_usd": 100000, "max_cap_usd": 250000},
        {"name": "Standard_Merit_Pool", "utility_per_dollar": 1.1, "min_floor_usd": 80000, "max_cap_usd": 400000},
    ]
    ok = optimise_compensation_merit_budget(500000, groups)
    assert ok["feasible"] is True
    assert ok["total_allocated_usd"] == 500000.0
    assert ok["budget_shadow_price"] > 0
    assert ok["individual_selection_performed"] is False

    # Budget below mandatory equal-pay + compression floors MUST report infeasible
    infeas = optimise_compensation_merit_budget(250000, groups)
    assert infeas["feasible"] is False
    assert infeas["minimum_required_floors_usd"] == 300000
