"""Tests for R66 India 2026 Statutory Payroll Engine (EPF S.O. 5109(E), ESIC Ceil Rounding, KA PT & MW)."""

from datetime import date
from india_statutory_2026 import (
    compute_epf_eps,
    compute_esic,
    compute_karnataka_pt,
    screen_karnataka_may2026_floor,
)


def test_epf_so_5109_effective_date_transition():
    before = compute_epf_eps(30000.0, date(2026, 9, 16))
    assert before["statutory_ceiling_inr"] == 15000.0
    assert before["employee_epf_inr"] == 1800
    assert before["employer_eps_inr"] == 1250
    assert before["employer_epf_inr"] == 550

    after = compute_epf_eps(30000.0, date(2026, 9, 17))
    assert after["statutory_ceiling_inr"] == 25000.0
    assert after["employee_epf_inr"] == 3000
    assert after["employer_eps_inr"] == 2083
    assert after["employer_epf_inr"] == 917


def test_esic_next_higher_rupee_rounding_and_pwd_ceiling():
    r = compute_esic(21000.0, is_pwd=False)
    assert r["eligible"] is True
    assert r["employee_esic_inr"] == 158  # ceil(157.50)
    assert r["employer_esic_inr"] == 683  # ceil(682.50)

    over = compute_esic(22000.0, is_pwd=False)
    assert over["eligible"] is False

    pwd = compute_esic(22000.0, is_pwd=True)
    assert pwd["eligible"] is True


def test_karnataka_pt_annual_total_2500():
    annual = sum(compute_karnataka_pt(m, True)["pt_inr"] for m in range(1, 13))
    assert annual == 2500


def test_karnataka_may2026_floor_routes_to_counsel_no_autonomous_write():
    res = screen_karnataka_may2026_floor(19500.0)
    assert res["shortfall_inr"] == 4907.23
    assert res["action"] == "ROUTE_TO_HUMAN_COUNSEL_REVIEW"
    assert res["autonomous_payroll_write"] is False
