"""Decommissioning, the monitoring plan as data, and incident notices to employees (synthetic)."""
import datetime as dt
import re

DC = {
    "DC-1": "new use stopped and the entry point removed",
    "DC-2": "the people who used it, and representatives, told what replaces it",
    "DC-3": "open requests and appeals routed to a named person",
    "DC-4": "derived data (embeddings, caches, features) deleted, with evidence",
    "DC-5": "trail and decision records kept until the retention date, then deleted",
    "DC-6": "service identities, keys and vendor access revoked",
    "DC-7": "supplier's return and deletion confirmed in writing",
    "DC-8": "board row set to retired, with the decision record",
    "DC-9": "the replacement's evaluation covers every case the old service decided",
}


def add_years(d: dt.date, n: int) -> dt.date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return d.replace(year=d.year + n, day=28)


def retention_until(r: dict) -> tuple:
    """Keep the trail until the latest of the reasons to keep it; name the reason that binds."""
    f = dt.date.fromisoformat
    reasons = {"policy period after the last decision": add_years(f(r["last_decision"]), r["policy_years"]),
               "open appeals closed plus 90 days": f(r["open_appeals_close"]) + dt.timedelta(days=90)}
    if r.get("eu_high_risk"):
        retired = f(r["retired"])
        reasons["EU AI Act Art 26(6) floor: six months of logs"] = retired + dt.timedelta(days=183)
    if r.get("legal_hold_end"):
        reasons["legal hold"] = f(r["legal_hold_end"])
    binding = max(reasons, key=reasons.get)
    return reasons[binding], binding


def decommission_open(r: dict) -> list:
    return [k for k in DC if not r["done"].get(k, False)]


PLAN_ELEMENTS = ("metric", "threshold", "owner", "every", "source", "action",
                 "user_input", "appeal_override", "incident_link", "change_trigger", "retire_trigger")


def plan_gaps(plan: dict) -> dict:
    """MANAGE 4.1 asks for monitoring that captures input, appeal and override, decommissioning,
    incident response, recovery and change management; each live service's plan is checked for all."""
    return {svc: [e for e in PLAN_ELEMENTS if not rows.get(e)] for svc, rows in plan.items()}


NOTICE_PARTS = ("what happened", "which of your information", "when", "what we have done",
                "what it means for you", "what you can do", "who to contact", "how to complain")


def notice_problems(text: str, facts: dict) -> list:
    out = []
    low = text.lower()
    for part in NOTICE_PARTS:
        if f"[{part}]" not in low:
            out.append(f"NT-1 missing section: {part}")
    if re.search(r"\{\w+\}|tbc|xx", low):
        out.append("NT-2 unfilled placeholder")
    for k, v in facts.items():
        if str(v) not in text:
            out.append(f"NT-3 fact not stated as recorded: {k}")
    sentences = [s for s in re.split(r"[.!?]\s", re.sub(r"\[[^\]]+\]", "", text)) if s.strip()]
    longest = max(len(s.split()) for s in sentences)
    if longest > 30:
        out.append(f"NT-4 a sentence of {longest} words; keep each under 30")
    for w in ("model", "LLM", "inference", "embedding", "token"):
        if re.search(r"\b" + w + r"\b", text, re.I):
            out.append(f"NT-5 jargon: {w}")
    return out


def notice_due(contained: str, working_days: int = 5) -> str:
    """Hartwell's own standard (hypothetical policy, not a legal deadline): tell people within
    five working days of containment. Legal clocks are assessed separately (Chapter 23)."""
    d = dt.date.fromisoformat(contained)
    n = 0
    while n < working_days:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return d.isoformat()
