"""Risk register with key risk indicators, internal audit sampling, a board page bound to its sources,
and the Chapter 34 NIST AI RMF crosswalk extended with the Chapter 35 controls (synthetic)."""
import math
import t35_data  # noqa: F401  (puts the Chapter 34 companion on the path)
import crosswalk as X34
from release import binom_cdf
from pilot import cp_upper

# ---------- risk register: likelihood and impact 1 to 5 (the forum's scale; hypothetical) ----------
RISKS = [
    # id, risk, likelihood, impact, control effect (steps of likelihood removed), KRI, KRI value, KRI limit
    ("RR-1", "an agent reads data its user may not see", 3, 5, 2, "denied-case failures in the last release", 0, 0),
    ("RR-2", "a model endpoint outage outlasts the manual switch", 3, 3, 1, "years in 100 with an outage beyond 7 h (modelled)", 17, 10),
    ("RR-3", "errors go unchallenged because people do not appeal", 4, 4, 1, "share of audited errors that become upheld appeals", 7, 25),
    ("RR-4", "a retired service keeps data or access", 3, 3, 1, "decommissioning checks open past 90 days", 3, 0),
    ("RR-5", "a supplier failure stops hiring", 2, 4, 1, "months since the last passed contingency test", 2, 12),
    ("RR-6", "a release reaches production without its owner", 2, 4, 1, "releases in the quarter without the owner's approval", 1, 0),
]
APPETITE = 9    # residual score above which the forum must act (hypothetical)


def kri_breached(value, limit, higher_is_worse: bool = True) -> bool:
    return value > limit if higher_is_worse else value < limit


def residual(r) -> dict:
    rid, name, lik, imp, eff, kri, val, lim = r
    hiw = rid != "RR-3"     # for RR-3 a low catch share is the bad direction
    res_l = max(1, lik - eff)
    breached = kri_breached(val, lim, hiw)
    if breached:            # a breached indicator says the control is not working as scored
        res_l = lik
    return {"id": rid, "inherent": lik * imp, "residual": res_l * imp, "kri_breached": breached,
            "act": res_l * imp > APPETITE or breached}


# ---------- internal audit attribute sampling ----------
def attribute_n(tolerable: float, conf: float = 0.95, allowed: int = 0) -> int:
    """Smallest sample such that finding `allowed` or fewer deviations supports a deviation rate below tolerable."""
    n = allowed + 1
    while binom_cdf(allowed, n, tolerable) > 1 - conf:
        n += 1
    return n


def audit_conclusion(deviations: int, n: int, tolerable: float, conf: float = 0.95) -> dict:
    ub = cp_upper(deviations, n, conf)
    return {"upper": ub, "relies": ub <= tolerable}


# ---------- board page: every figure must name the record it came from ----------
def board_problems(lines: list, records: dict) -> list:
    out = []
    for i, ln in enumerate(lines, 1):
        src, val = ln.get("source"), ln.get("value")
        if not src:
            out.append(f"BP-1 line {i}: no source record")
        elif src not in records:
            out.append(f"BP-2 line {i}: source {src} not found")
        elif records[src] != val:
            out.append(f"BP-3 line {i}: says {val}, record says {records[src]}")
        if ln.get("kind") not in ("measured", "modelled", "synthetic", "claimed"):
            out.append(f"BP-4 line {i}: evidence kind not labelled")
    return out


# ---------- crosswalk: Chapter 34 rows kept, Chapter 35 rows added ----------
SUBCATS = dict(X34.SUBCATS)
SUBCATS.update({
    "GOVERN 1.5": "ongoing monitoring and periodic review of the risk management process, with review frequency",
    "MEASURE 2.7": "AI system security and resilience evaluated and documented",
    "MANAGE 2.3": "procedures followed to respond to and recover from a previously unknown risk",
})
T35_CONTROLS = {
    "DC-1 to DC-9 decommissioning checks":        ["GOVERN 1.7", "MANAGE 4.1"],
    "Appeal outcomes in the evaluation (AP-1, AP-2)": ["MEASURE 3.3", "MANAGE 4.1"],
    "Monitoring plan with eleven elements":       ["MANAGE 4.1", "GOVERN 1.5"],
    "Employee incident notice (NT-1 to NT-5)":    ["MANAGE 4.3"],
    "Tested supplier contingency (SC-1 to SC-6)": ["GOVERN 6.2", "MANAGE 3.1"],
    "Release manifest and promotion (PR-1 to PR-6)": ["MANAGE 2.4", "MEASURE 2.7"],
    "Sequential canary with a human stop":        ["MANAGE 2.3", "MANAGE 2.4"],
    "Recovery targets and manual route":          ["MEASURE 2.7", "MANAGE 2.3"],
    "Risk register, indicators and board page":   ["GOVERN 1.5", "GOVERN 2.3"],
    "Internal audit attribute testing":           ["MEASURE 1.3", "GOVERN 1.5"],
}
CONTROLS = {**X34.CONTROLS, **T35_CONTROLS}
PARTIAL = {
    "MEASURE 2.7": "resilience is modelled on assumed outage rates; security testing (intrusion, prompt injection) is not covered here",
    "MANAGE 4.3": "employees are told of incidents under a written standard, tested on one case; no measure of whether notices are understood",
}
# How far each control's evidence goes in this book: nothing has operating evidence from a real organisation.
EVIDENCE = {c: ("synthetic test" if c in T35_CONTROLS else "designed") for c in CONTROLS}


def coverage(subcats=None, controls=None, partial=None) -> dict:
    subcats, controls, partial = subcats or SUBCATS, controls or CONTROLS, PARTIAL if partial is None else partial
    out = {}
    for sc in subcats:
        ctl = [c for c, scs in controls.items() if sc in scs]
        status = "gap" if not ctl else ("partial" if sc in partial else "mapped")
        out[sc] = {"status": status, "controls": ctl}
    return out


def check() -> list:
    probs = []
    for c, scs in CONTROLS.items():
        for sc in scs:
            if sc not in SUBCATS:
                probs.append(f"{c}: unknown subcategory {sc}")
    return probs + [f"partial note for unknown {sc}" for sc in PARTIAL if sc not in SUBCATS]
