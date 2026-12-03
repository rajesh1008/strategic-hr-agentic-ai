"""Contingent engagement lifecycle with a separately authenticated dispatcher (Chapter 32).

The agent identity may propose and draft; only named people review, approve and end;
only the dispatcher sends anything to an agency, a contractor or a worker.
"""
import hashlib, hmac, json

STATES = ["requested", "status_reviewed", "representatives_informed", "approved", "active",
          "extension_review", "ended"]
NEXT = {"requested": {"status_reviewed"}, "status_reviewed": {"representatives_informed"},
        "representatives_informed": {"approved"}, "approved": {"active"},
        "active": {"extension_review", "ended"}, "extension_review": {"active", "ended"}}
WHO = {"status_reviewed": "counsel", "representatives_informed": "employee_relations",
       "approved": "budget_owner", "active": "dispatcher", "extension_review": "counsel", "ended": "budget_owner"}
AGENT = "agent:hr-assistant"


def digest(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k not in ("log", "approvals")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def sign(key: bytes, who: str, d: str) -> str:
    return hmac.new(key, f"{who}|{d}".encode(), "sha256").hexdigest()


def move(rec: dict, to: str, actor: str, role: str, evidence: str | None = None) -> dict:
    cur = rec["state"]
    if to not in NEXT.get(cur, set()):
        raise PermissionError(f"{cur} -> {to} not allowed")
    if actor == AGENT:
        raise PermissionError("agent identity may propose, not move an engagement")
    if role != WHO[to]:
        raise PermissionError(f"{to} needs role {WHO[to]}, not {role}")
    if to == "status_reviewed" and not evidence:
        raise PermissionError("status review needs the counsel packet id")
    if to == "representatives_informed" and rec.get("juris") == "DE" and evidence != "s99-consent":
        raise PermissionError("Germany: council consent under s.99 recorded before approval")
    rec["state"] = to
    rec.setdefault("log", []).append((cur, to, actor, role, evidence))
    return rec


class Dispatcher:
    """Holds its own credential; checks a signed approval bound to the exact record."""

    def __init__(self, key: bytes, approver_keys: dict[str, bytes]):
        self._key, self._approvers = key, approver_keys

    def activate(self, rec: dict, approval: dict, today, clocks: dict) -> str:
        if rec["state"] != "approved":
            return "REFUSE: not approved"
        who = approval.get("by")
        if who not in self._approvers:
            return "REFUSE: unknown approver"
        if approval.get("sig") != sign(self._approvers[who], who, digest(rec)):
            return "REFUSE: approval not bound to this record"
        if clocks.get("over_max"):
            return "REFUSE: assignment would pass the statutory maximum"
        if rec.get("juris") == "UK" and clocks.get("awr_week") is not None and not rec.get("equal_terms_from_week"):
            return "REFUSE: no equal-terms date set for the AWR qualifying week"
        rec["state"] = "active"
        rec.setdefault("log", []).append(("approved", "active", "dispatcher", "dispatcher", str(today)))
        return "SENT"
