"""Human capital numbers for disclosure, computed by code from the employee file (synthetic).

Formulas follow the text of ESRS S1 (2026 revised, as displayed by EFRAG) where it gives one; the
mapping to ISO 30414:2025 is to its eleven reporting areas only, because its metric definitions
(Annex A) were not read."""
import datetime as dt
from collections import Counter
from statistics import mean, median

LEAVE_REASONS_S1 = ("voluntary", "dismissal", "retirement", "death_in_service")


def on_roll(rows, day):
    return [r for r in rows if r["start"] <= day and (r["leave"] is None or r["leave"] > day)]


def headcount_by(rows, day, key):
    return Counter(r[key] for r in on_roll(rows, day))


def avg_headcount(rows, start, end, method):
    """'ends': mean of opening and closing headcount; 'monthly': mean of the twelve month-end counts."""
    if method == "ends":
        return (len(on_roll(rows, start - dt.timedelta(days=1))) + len(on_roll(rows, end))) / 2
    days = [dt.date(end.year, m + 1, 1) - dt.timedelta(days=1) for m in range(1, 12)] + [end]
    return mean(len(on_roll(rows, d)) for d in days)


def turnover_permanent(rows, start, end, method):
    """ESRS S1 AR 11: leavers (voluntary, dismissal, retirement, death in service) / average headcount."""
    perm = [r for r in rows if r["contract"] == "permanent"]
    leavers = sum(1 for r in perm if r["leave"] and start <= r["leave"] <= end and r["reason"] in LEAVE_REASONS_S1)
    return leavers, avg_headcount(perm, start, end, method), leavers / avg_headcount(perm, start, end, method)


def gender_pay_gap(rows, day):
    """ESRS S1-15 41(a): (mean male hourly - mean female hourly) / mean male hourly."""
    staff = on_roll(rows, day)
    m = mean(r["hourly"] for r in staff if r["gender"] == "M")
    f = mean(r["hourly"] for r in staff if r["gender"] == "F")
    return (m - f) / m


def remuneration_ratio(rows, day):
    """ESRS S1-15 41(b): highest-paid individual / median of everyone else's annual total remuneration."""
    pay = sorted((r["annual"] for r in on_roll(rows, day)), reverse=True)
    return pay[0] / median(pay[1:])


def fte_gap(rows, day):
    """S1-5 20(e): headcount here against the FTE a financial statement may report; explain if they differ."""
    staff = on_roll(rows, day)
    return len(staff), round(sum(r["fte"] for r in staff), 1)


def suppress(table, k):
    """Primary suppression of cells below k, then complementary suppression so no row total betrays a cell."""
    out = {row: dict(cells) for row, cells in table.items()}
    for row, cells in out.items():
        small = [c for c, v in cells.items() if 0 < v < k]
        if len(small) == 1:
            rest = sorted((v, c) for c, v in cells.items() if c not in small and v > 0)
            if rest:
                small.append(rest[0][1])
        for c in small:
            cells[c] = None
    return out


ISO30414_AREAS = ("workforce composition", "diversity", "costs", "productivity",
                  "health, safety, and well-being", "leadership, culture and engagement",
                  "compliance, ethics, and workforce relations", "recruitment",
                  "mobility and succession planning", "workforce turnover",
                  "skills, capabilities, and development")
# the book's own placement of each computed number in an ISO 30414:2025 area (area names from the ISO abstract)
AREA_OF = {"headcount by gender and country": "workforce composition",
           "contract types": "workforce composition",
           "gender pay gap": "diversity",
           "remuneration ratio": "costs",
           "turnover of permanent employees": "workforce turnover",
           "named-human count": "compliance, ethics, and workforce relations"}


def area_gaps():
    covered = set(AREA_OF.values())
    return [a for a in ISO30414_AREAS if a not in covered]
