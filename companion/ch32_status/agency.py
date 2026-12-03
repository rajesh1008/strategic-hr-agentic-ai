"""Agency-worker and contract-labour clocks (Chapter 32). Synthetic inputs; counsel confirms.

UK: Agency Workers Regulations 2010 reg 7 qualifying period (R-268).
DE: AUeG s.1(1b) 18-month maximum and s.8(4) nine-month equal-pay deviation (R-643);
    BetrVG s.7 vote after more than three months (R-644); s.99 participation (AUeG s.14(3)).
IN: OSH Code 2020 s.45 applicability and s.57 core-activity prohibition (R-648).
"""
from datetime import date, timedelta

# Reasons a UK break carries the clock forward (reg 7(8)); with the longest break allowed.
UK_BREAKS = {"any": 6, "sickness": 28, "jury": 28, "maternity": None, "statutory_leave": None,
             "shutdown": None, "strike": None}


def awr_clock(weeks: list[tuple[int, str]]) -> dict:
    """weeks: (calendar week number, state) in order, state 'work', 'break:<reason>' or 'role_change_notified' (a role
    change the agency did not notify in writing is just 'work').

    Returns the week the 12-week qualifying period completes, or None, and the trace.
    Simplifications, stated: a role change counts only if the agency told the worker in
    writing (reg 7(3)); the deemed-working rule for pregnancy and leave (reg 7(6)) is
    applied by counting those weeks as worked; breaks are measured in whole weeks."""
    count, brk, brk_reason, trace = 0, 0, None, []
    for wk, st in weeks:
        if st == "work":
            if brk:
                lim = UK_BREAKS.get(brk_reason, 6)
                if lim is not None and brk > lim:
                    trace.append((wk, f"reset after {brk}-week {brk_reason} break"))
                    count = 0
                brk, brk_reason = 0, None
            count += 1
            if count == 12:
                trace.append((wk, "qualifying period complete"))
                return {"complete_week": wk, "trace": trace}
        elif st == "role_change_notified":
            count, brk = 0, 0
            trace.append((wk, "substantively different role, notified in writing: clock restarts"))
        elif st.startswith("break:"):
            reason = st.split(":", 1)[1]
            if reason in ("maternity", "statutory_leave"):
                count += 1
                trace.append((wk, f"{reason}: deemed working"))
                if count == 12:
                    trace.append((wk, "qualifying period complete"))
                    return {"complete_week": wk, "trace": trace}
                continue
            if brk_reason not in (None, reason):
                reason = "any"
            brk += 1; brk_reason = reason
        else:
            raise ValueError(f"unknown state {st}")
    return {"complete_week": None, "trace": trace}


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year; m += 1
    import calendar
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def aueg_clock(assignments: list[tuple[date, date]], deviation_by_agreement: bool = True) -> dict:
    """assignments: (start, end) of the same worker at the same hirer, any agency, in order.

    Earlier assignments count in full if the gap is not more than three months (s.1(1b),
    s.8(4)). Returns the counted start, the latest lawful end (18 months) and the date equal
    pay is owed if a collective agreement deviated (nine months)."""
    counted = assignments[0][0]
    for (s0, e0), (s1, e1) in zip(assignments, assignments[1:]):
        if s1 > add_months(e0, 3):
            counted = s1
    last_end = assignments[-1][1]
    max_end = add_months(counted, 18) - timedelta(days=1)
    eq = add_months(counted, 9) if deviation_by_agreement else counted
    return {"counted_from": counted, "max_end": max_end, "over_max": last_end > max_end,
            "equal_pay_from": eq}


def betrvg_vote(start: date, on: date) -> bool:
    """An agency worker deployed for more than three months may vote in the council election (s.7)."""
    return on > add_months(start, 3)


def before_assignment_de(req: dict) -> list[str]:
    """Checks before a German agency worker is taken on. Refusals, not advice."""
    out = []
    if not req.get("council_s99_consent"):
        out.append("DE-1 council not yet heard under BetrVG s.99 (AUeG s.14(3))")
    if not req.get("designated_as_aueg"):
        out.append("DE-2 contract does not expressly designate the supply as Arbeitnehmerueberlassung (s.1(1))")
    if not req.get("agency_permit"):
        out.append("DE-3 agency permit not on file (s.1(1))")
    if req.get("hartwell_instructs") and not req.get("designated_as_aueg"):
        out.append("DE-4 a 'service contract' whose staff take our instructions looks like labour supply: counsel")
    return out


def india_contract_labour(site: dict) -> list[str]:
    """OSH Code checks per establishment. Core-activity questions go to counsel; the
    appropriate Government decides disputed questions (s.57(2))."""
    out = []
    total = sum(c["headcount"] for c in site["contracts"])
    if total >= 50:
        out.append(f"IN-1 Part applies: {total} contract labour (threshold 50, s.45)")
    for c in site["contracts"]:
        if c["activity"] in ("sanitation", "security", "canteen", "housekeeping", "transport"):
            continue
        exceptions = [k for k in ("ordinarily_contracted", "not_full_time", "sudden_increase") if c.get(k)]
        if c.get("core", True) and not exceptions:
            out.append(f"IN-2 {c['id']}: {c['activity']} may be a core activity with no s.57 exception recorded: counsel")
        elif c.get("core", True):
            out.append(f"IN-3 {c['id']}: core activity relying on s.57 exception {exceptions[0]}: evidence on file?")
    return out
