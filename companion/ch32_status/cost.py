"""Re-pricing Chapter 31's borrow option with the legal clocks (synthetic assumptions)."""

def uk_agency_cost(weeks: int, pay_before: float, pay_comparator: float, oncost: float, margin: float,
                   qualify_week: int | None = 12) -> dict:
    """Weekly charge = pay x (1 + on-costs) x (1 + agency margin). From the week after the
    qualifying period, pay rises to the comparable employee's basic pay (AWR reg 5)."""
    before = pay_before * (1 + oncost) * (1 + margin)
    after = pay_comparator * (1 + oncost) * (1 + margin)
    n_before = weeks if qualify_week is None else min(weeks, qualify_week)
    total = n_before * before + max(0, weeks - n_before) * after
    return {"weekly_before": round(before, 2), "weekly_after": round(after, 2), "total": round(total, 2)}


def de_agency_cost(months: int, pay_agreement: float, pay_equal: float, oncost: float, margin: float,
                   eq_month: int = 9, max_months: int = 18) -> dict:
    """Monthly charge with equal pay owed from month 10 where an agreement deviated (s.8(4)).
    Months past the 18-month maximum cannot be bought: they are returned as unfillable."""
    m_ok = min(months, max_months)
    before = pay_agreement * (1 + oncost) * (1 + margin)
    after = pay_equal * (1 + oncost) * (1 + margin)
    total = min(m_ok, eq_month) * before + max(0, m_ok - eq_month) * after
    return {"monthly_before": round(before, 2), "monthly_after": round(after, 2), "total": round(total, 2),
            "unfillable_months": max(0, months - max_months)}


def expected(cost: float, p: float) -> float:
    return round(cost / p, 2)
