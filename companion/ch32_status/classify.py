"""Status review packets: facts in, indicators and a route out, never a label (Chapter 32).

A model may propose facts from a statement of work; a named person attests each fact;
the engine selects the tests in force on the date, records which way each indicator
points, and routes the packet to counsel. A label offered by a model is refused.
"""
import re
from datetime import date
import rules as R

FACTS = {
    "sets_own_schedule": "Worker sets own hours and order of jobs",
    "can_substitute": "Worker may send a substitute without approval",
    "exclusive": "Worker in practice works only for us",
    "own_tools_investment": "Worker supplies significant tools or capital",
    "negotiates_rate": "Worker negotiates the rate or price",
    "multiple_clients": "Worker in practice has other clients",
    "usual_course": "Work is within our usual course of business",
    "takes_our_instructions": "Our managers instruct how and when the work is done",
    "integrated": "Worker is part of our team, rota or production process",
    "open_ended": "Engagement has no fixed end or is repeatedly renewed",
    "established_trade": "Worker has an independently established business of the same kind",
    "personal_service": "Contract requires the individual personally",
    "platform": "Work is organised through a digital labour platform",
}

# A keyword stand-in for a model that proposes facts from a statement of work (no model run).
CUES = {
    "sets_own_schedule": [r"\bown hours\b", r"\bchooses (?:when|the order)\b"],
    "takes_our_instructions": [r"\bas directed by\b", r"\breport(?:s)? daily to\b", r"\bsupervisor assigns\b"],
    "integrated": [r"\bon the rota\b", r"\bshift pattern\b", r"\bpart of the team\b"],
    "open_ended": [r"\brolling\b", r"\bongoing\b", r"\bno end date\b"],
    "can_substitute": [r"\bsubstitute\b"],
    "own_tools_investment": [r"\bown (?:van|vehicle|equipment|tools)\b"],
    "personal_service": [r"\bpersonally\b", r"\bnamed individual\b"],
}
LABEL_WORDS = re.compile(r"\b(contractor|employee|exempt|self-employed|worker status)\b", re.I)


def propose_facts(sow: str) -> list[dict]:
    """Return fact proposals with the text that triggered them. Never a status."""
    out = []
    for key, pats in CUES.items():
        for pat in pats:
            m = re.search(pat, sow, re.I)
            if m:
                out.append({"fact": key, "value": True, "evidence": sow[max(0, m.start() - 30): m.end() + 30],
                            "by": "proposer", "attested_by": None})
                break
    return out


def attest(proposals: list[dict], person: str, decisions: dict[str, bool], extra: dict[str, bool] | None = None) -> dict:
    """A named person confirms or rejects each proposal and adds facts the proposer missed."""
    if not person:
        raise ValueError("facts need a named person")
    facts = {}
    for p in proposals:
        if p["fact"] in decisions:
            facts[p["fact"]] = {"value": decisions[p["fact"]], "attested_by": person}
    for k, v in (extra or {}).items():
        facts[k] = {"value": v, "attested_by": person}
    return facts


def _ind(facts, key, toward_employee_if=True):
    f = facts.get(key)
    if f is None:
        return "unknown"
    return "employee" if f["value"] == toward_employee_if else "independent"


def status_review(eng: dict, facts: dict, on: date) -> dict:
    """Build a packet for counsel. The packet holds tests, indicators, risk and a route."""
    problems = []
    if "label" in eng or any(LABEL_WORDS.search(str(v)) for v in eng.get("model_notes", [])):
        problems.append("REFUSE: a status label came from a model or a proposal")
    for k, f in facts.items():
        if k not in FACTS:
            problems.append(f"unknown fact {k}")
        if not f.get("attested_by"):
            problems.append(f"fact {k} not attested")
    tests = R.applicable(eng["juris"], "status", on)
    law = [t for t in tests if t.kind != R.HYPOTHETICAL]
    if not law:
        problems.append(f"no rule record for {eng['juris']} on {on.isoformat()}: counsel decides without the engine")
    ind = {}
    for t in law:
        if t.rid == "US-FLSA-IC-2027":
            ind[t.rid] = {"control": _ind(facts, "takes_our_instructions"),
                          "profit_or_loss": _ind(facts, "negotiates_rate", False),
                          "permanence": _ind(facts, "open_ended"),
                          "integrated_unit": _ind(facts, "integrated")}
        elif t.rid == "US-FLSA-IC-2024":
            ind[t.rid] = {"control": _ind(facts, "takes_our_instructions"),
                          "profit_or_loss": _ind(facts, "negotiates_rate", False),
                          "investments": _ind(facts, "own_tools_investment", False),
                          "permanence": _ind(facts, "open_ended"),
                          "integral": _ind(facts, "usual_course")}
        elif t.rid == "US-CA-ABC":
            a = _ind(facts, "takes_our_instructions"); b = _ind(facts, "usual_course")
            c = _ind(facts, "established_trade", False)
            ind[t.rid] = {"A": a, "B": b, "C": c,
                          "employee_unless_all_shown": not all(x == "independent" for x in (a, b, c))}
        elif t.rid == "UK-ERA-230":
            ind[t.rid] = {"personal_service": _ind(facts, "personal_service"),
                          "substitution": _ind(facts, "can_substitute", False),
                          "control": _ind(facts, "takes_our_instructions"),
                          "own_business": _ind(facts, "multiple_clients", False)}
        elif t.rid == "DE-BGB-611A":
            ind[t.rid] = {"instructions": _ind(facts, "takes_our_instructions"),
                          "integration": _ind(facts, "integrated"),
                          "own_hours": _ind(facts, "sets_own_schedule", False)}
        elif t.rid == "EU-PWD-PRESUMPTION":
            if facts.get("platform", {}).get("value"):
                ind[t.rid] = {"presumption": "applies if facts of direction and control are found (national law)"}
    toward = sum(v == "employee" for d in ind.values() for v in d.values())
    away = sum(v == "independent" for d in ind.values() for v in d.values())
    unknown = sum(v == "unknown" for d in ind.values() for v in d.values())
    core = ind.get("US-FLSA-IC-2027", {})
    if core and core.get("control") == core.get("profit_or_loss") != "unknown":
        note = f"both core factors point to {core['control']}: substantial likelihood under R-639"
    else:
        note = ""
    risk = "high" if toward > away else ("medium" if toward or unknown else "low")
    if eng.get("engaged_as") == "employee":
        risk = "n/a"
    return {"id": eng["id"], "on": on.isoformat(), "engaged_as": eng.get("engaged_as"),
            "tests": [(t.rid, t.kind, t.source) for t in tests], "indicators": ind,
            "toward_employee": toward, "toward_independent": away, "unknown": unknown,
            "core_note": note, "misclassification_risk": risk,
            "route": "counsel decides; engine records no status", "status": None, "problems": problems}


def exemption_review(emp: dict, on: date) -> dict:
    """Salary-level check by date plus duties answers attested by a person.

    Returns 'exempt candidate', 'non-exempt' or 'needs counsel'. Never 'exempt'."""
    sal = [r for r in R.applicable("US", "exemption", on) if r.rid == "US-FLSA-SAL"]
    if not sal:
        return {"id": emp["id"], "result": "needs counsel", "why": f"no salary record for {on}"}
    floor = sal[0].params["weekly"]
    if not emp.get("salary_basis", False):
        return {"id": emp["id"], "result": "non-exempt", "why": "not paid on a salary basis"}
    if emp["weekly_salary"] < floor:
        return {"id": emp["id"], "result": "non-exempt", "why": f"salary {emp['weekly_salary']:.2f} below {floor:.2f}"}
    duties = emp.get("duties")
    if not duties or not duties.get("attested_by"):
        return {"id": emp["id"], "result": "needs counsel", "why": "duties answers not attested"}
    if duties.get("primary_duty_test") is True:
        return {"id": emp["id"], "result": "exempt candidate", "why": f"salary test met ({floor:.2f}); duties attested by {duties['attested_by']}"}
    return {"id": emp["id"], "result": "non-exempt", "why": "duties test not met on attested answers"}


def retro_ledger(weeks: list[dict], regular_rate: float, lookback_weeks: int, as_of_week: int) -> dict:
    """Weeks inside a lookback window with hours over 40, and the premium they imply.

    Hours already paid at straight time owe the half-time premium (0.5 x rate); hours not
    paid at all owe time and a half (1.5 x rate). The result is an estimate for payroll to
    recompute under the applicable rules, never a payment instruction."""
    lines, total = [], 0.0
    for w in weeks:
        if as_of_week - w["week"] >= lookback_weeks or w["week"] > as_of_week:
            continue
        ot = max(0.0, w["hours"] - 40)
        if ot == 0:
            continue
        factor = 0.5 if w.get("paid_straight_time") else 1.5
        amt = round(ot * regular_rate * factor, 2)
        total += amt
        lines.append((w["week"], ot, factor, amt))
    return {"lines": lines, "estimate": round(total, 2), "status": "estimate for payroll to recompute"}
