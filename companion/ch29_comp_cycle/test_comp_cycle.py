from decimal import Decimal as D
import pytest
from comp_cycle import *

def test_age_twelve_months():
    assert age(D(112000), D("0.034"), 12).quantize(D("0.01")) == D("115808.00")
def test_age_rejects_future_survey():
    with pytest.raises(ValueError): age(D(1), D("0.03"), -1)
def test_blend_excludes_thin_cut():
    pts = [{"match": "exact", "orgs": 4, "aged": D(1)}, {"match": "close", "orgs": 10, "aged": D(2)}]
    assert blend(pts) == D(2)
def test_blend_all_thin_raises():
    with pytest.raises(ValueError): blend([{"match": "exact", "orgs": 3, "aged": D(1)}])
def test_structure_spread():
    lo, mid, hi = structure(D(100), D("0.5"))
    assert (hi - lo) / lo == D("0.5") and (lo + hi) / 2 == mid
def test_band_edges():
    assert band(D("0.8999")) == 0 and band(D("0.90")) == 1 and band(D("1.10")) == 3
def test_guideline_bad_rating():
    with pytest.raises(ValueError): guideline(6, D(1))
def test_cap_moves_excess_to_lump_sum():
    e = {"salary": D(100), "rating": 5, "cr": D("0.8"), "max": D(103), "prorate": D(1)}
    assert increase(e, D(1)) == (D(3), D("3.0"))
def test_solver_meets_budget_with_caps():
    pop = [{"salary": D(100), "rating": 5, "cr": D("0.8"), "max": D(103), "prorate": D(1)},
           {"salary": D(100), "rating": 3, "cr": D("1.0"), "max": D(200), "prorate": D(1)}]
    k = solve_scale(pop, D(8))
    assert abs(sum(increase(e, k)[0] for e in pop) - 8) <= D("0.5")
def test_solver_unreachable_budget():
    pop = [{"salary": D(100), "rating": 5, "cr": D("0.8"), "max": D(101), "prorate": D(1)}]
    with pytest.raises(ValueError): solve_scale(pop, D(50))
def test_code_wages_half_rule():
    c = {"basic": D(18000), "hra": D(9000), "special": D(14000), "conv": D(1600), "pf": D(2160)}
    k = {"basic": "wage", "hra": "excl", "special": "excl", "conv": "excl", "pf": "other"}
    assert code_wages(c, k) == D(21300)
def test_code_wages_no_addback_when_half_or_less():
    assert code_wages({"b": D(50), "h": D(50)}, {"b": "wage", "h": "excl"}) == D(50)
def test_epf_ceiling_2026():
    r = epf(D(30000))
    assert r["base"] == 25000 and r["employer_eps"] == 2083 and r["employee"] == 3000
def test_gratuity_part_year_rule():
    assert gratuity(D(26000), 5, 6) == D(75000) and gratuity(D(26000), 5, 7) == D(90000)
def test_gratuity_ceiling():
    assert gratuity(D(5000000), 30, 0) == D(2000000)
def test_reconcile_clean_releases():
    a = [{"id": "A", "new": D(1)}]
    assert reconcile(a, [dict(a[0])])["release"] is True
def test_reconcile_duplicate_blocks():
    a = [{"id": "A", "new": D(1)}]
    assert reconcile(a, [dict(a[0]), dict(a[0])])["release"] is False
def test_submission_count_mismatch_blocks():
    m = {"J1": {"code": "S1", "status": "approved"}}
    r = [{"id": "1", "job": "J1", "country": "US", "base": D(10), "as_of": "x"}]
    assert validate_submission(r, m, "x", 2)["submit"] is False
