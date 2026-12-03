"""R66 India Statutory Payroll Engine (2026 Effective-Dated Rules; Req 5.1–5.4, 7.4).

Implements verified 2026 effective-dated Indian statutory payroll arithmetic with explicit
legal-admission boundaries:
  - EPF/EPS S.O. 5109(E) (eff 2026-09-17): INR 25,000 wage ceiling (vs INR 15,000 prior).
  - ESIC: 0.75% employee / 3.25% employer on INR 21,000 (INR 25,000 PwD) ceiling,
    rounded UP to the next higher rupee per share.
  - Karnataka Profession Tax (Act 33/2025): INR 200 x 11 months + INR 300 in Feb = INR 2,500/yr.
  - Karnataka May 2026 Minimum Wage Notification KA 411 LWA 2023 (WP 16145/2026 sub judice):
    computes candidate gap against Basic+VDA floor and routes to HUMAN_COUNSEL_REVIEW
    instead of autonomous payroll admission.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import math
from typing import Any

EPF_CEILING_25K_EFFECTIVE = date(2026, 9, 17)


def _round_rupee_half_up(amount: Decimal) -> int:
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def compute_epf_eps(code_wage_inr: float, pay_date: date) -> dict[str, Any]:
    if code_wage_inr < 0:
        raise ValueError("negative wage")
    ceiling = 25000.0 if pay_date >= EPF_CEILING_25K_EFFECTIVE else 15000.0
    instrument = "S.O. 5109(E) (2026-09-17)" if pay_date >= EPF_CEILING_25K_EFFECTIVE else "Pre-S.O. 5109(E) INR 15,000 ceiling"
    capped_base = Decimal(str(min(code_wage_inr, ceiling)))
    emp_epf = _round_rupee_half_up(capped_base * Decimal("0.12"))
    empr_eps = _round_rupee_half_up(capped_base * Decimal("0.0833"))
    empr_epf = emp_epf - empr_eps
    return {
        "pay_date": pay_date.isoformat(),
        "instrument": instrument,
        "statutory_ceiling_inr": ceiling,
        "capped_base_inr": float(capped_base),
        "employee_epf_inr": emp_epf,
        "employer_eps_inr": empr_eps,
        "employer_epf_inr": empr_epf,
    }


def compute_esic(gross_wage_inr: float, is_pwd: bool = False) -> dict[str, Any]:
    if gross_wage_inr < 0:
        raise ValueError("negative wage")
    ceiling = 25000.0 if is_pwd else 21000.0
    if gross_wage_inr > ceiling:
        return {"eligible": False, "ceiling_inr": ceiling, "employee_esic_inr": 0, "employer_esic_inr": 0}
    # Statutory ESIC rounding: each share rounded UP to the next higher rupee
    emp = math.ceil(gross_wage_inr * 0.0075)
    empr = math.ceil(gross_wage_inr * 0.0325)
    return {
        "eligible": True,
        "ceiling_inr": ceiling,
        "employee_esic_inr": emp,
        "employer_esic_inr": empr,
        "rounding_rule": "ceil_next_higher_rupee_per_share",
    }


def compute_karnataka_pt(month: int, liable_attested: bool) -> dict[str, Any]:
    if not (1 <= month <= 12):
        raise ValueError("invalid month")
    if not liable_attested:
        return {"month": month, "pt_inr": 0, "status": "EXEMPT_OR_UNATTESTED"}
    return {
        "month": month,
        "pt_inr": 300 if month == 2 else 200,
        "instrument": "Karnataka Amendment Act 33/2025",
    }


def screen_karnataka_may2026_floor(monthly_wage_inr: float, zone1_unskilled_floor_inr: float = 24407.23) -> dict[str, Any]:
    """Candidate benchmark screen against Notification KA 411 LWA 2023 (22 May 2026,
    sub judice WP 16145/2026 — interim stay declined by Karnataka HC). Routes any shortfall
    to human counsel review rather than silently mutating payroll."""
    shortfall = max(0.0, round(zone1_unskilled_floor_inr - monthly_wage_inr, 2))
    return {
        "instrument": "KA 411 LWA 2023 (2026-05-22; sub judice WP 16145/2026, no interim stay)",
        "candidate_floor_inr": zone1_unskilled_floor_inr,
        "monthly_wage_inr": monthly_wage_inr,
        "shortfall_inr": shortfall,
        "action": "ROUTE_TO_HUMAN_COUNSEL_REVIEW" if shortfall > 0 else "ABOVE_CANDIDATE_FLOOR_MONITOR",
        "autonomous_payroll_write": False,
    }
