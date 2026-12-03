"""Agent team, tool contracts and the listening-cycle state machine.

Reasoning agents (designer, theme assistant, action drafter) return
PROPOSALS only. Deterministic services (validator, guard, disclosure,
statistics) return results. Anything with an effect outside the
system (inviting employees, publishing results, closing a survey) is
done by the Dispatcher, a separate service with its own credential,
which acts only on a signed, current, role-correct human approval.
"""
from __future__ import annotations
import hashlib, hmac, json, time
from dataclasses import dataclass, field

STATES = ["DRAFT", "VALIDATED", "PRIVACY_APPROVED", "CONSULTED", "FIELDING", "CLOSED", "ANALYSED",
          "CHECKED", "RELEASED", "ACTIONS_AGREED", "EVALUATED", "WITHDRAWN"]
# (state, action): (next state, role that must approve or None if deterministic, dispatched effect?)
TRANSITIONS = {
    ("DRAFT", "validate"): ("VALIDATED", None, False),
    ("VALIDATED", "privacy_approve"): ("PRIVACY_APPROVED", "privacy_officer", False),
    ("PRIVACY_APPROVED", "record_consultation"): ("CONSULTED", "employee_representative", False),
    ("PRIVACY_APPROVED", "consultation_not_required"): ("CONSULTED", "privacy_officer", False),
    ("CONSULTED", "open_survey"): ("FIELDING", "listening_owner", True),
    ("FIELDING", "close_survey"): ("CLOSED", None, True),
    ("CLOSED", "analyse"): ("ANALYSED", None, False),
    ("ANALYSED", "disclosure_check"): ("CHECKED", None, False),
    ("CHECKED", "approve_release"): ("RELEASED", "listening_owner", True),
    ("RELEASED", "agree_actions"): ("ACTIONS_AGREED", "team_manager", False),
    ("ACTIONS_AGREED", "evaluate"): ("EVALUATED", None, False),
}
WITHDRAW_ROLES = {"listening_owner", "employee_representative"}
TERMINAL = {"EVALUATED", "WITHDRAWN"}
PROHIBITED_ITEM_WORDS = ("diagnos", "depression", "anxiety disorder", "medication", "pregnan", "union member", "religio")


def h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@dataclass
class Cycle:
    cycle_id: str
    artefact: dict                      # questionnaire + plan; its hash binds approvals
    requester: str
    countries: list
    state: str = "DRAFT"
    version: int = 0
    log: list = field(default_factory=list)

    def edit_artefact(self, new: dict, actor: str) -> None:
        """Any edit sends the cycle back to DRAFT: every approval was for
        the old text, and the hash binding makes them unusable anyway."""
        if self.state in TERMINAL or self.state in ("FIELDING", "CLOSED", "ANALYSED", "CHECKED", "RELEASED"):
            raise PermissionError("questionnaire is frozen once fielding starts")
        self.log.append({"from": self.state, "action": "edit", "to": "DRAFT", "actor": actor, "version": self.version})
        self.artefact, self.state, self.version = new, "DRAFT", self.version + 1

    def move(self, action: str, actor: str, note: str = "") -> None:
        if self.state in TERMINAL:
            raise PermissionError(f"{self.state} is terminal")
        if action == "withdraw":
            nxt = "WITHDRAWN"
        else:
            key = (self.state, action)
            if key not in TRANSITIONS:
                raise PermissionError(f"illegal transition {self.state} --{action}-->")
            nxt = TRANSITIONS[key][0]
        self.log.append({"from": self.state, "action": action, "to": nxt, "actor": actor, "version": self.version, "note": note})
        self.state, self.version = nxt, self.version + 1


# ---- deterministic tools -------------------------------------------------
def validate_questionnaire(q: dict, languages: list) -> dict:
    """Survey Validator. Blocks fielding on structural problems."""
    errs = []
    for it in q["items"]:
        missing = [l for l in languages if l not in it["text"]]
        if missing:
            errs.append(f"{it['id']}: no approved translation for {missing}")
        en = it["text"].get("en", "").lower()
        if any(w in en for w in PROHIBITED_ITEM_WORDS):
            errs.append(f"{it['id']}: asks about special-category or health status")
        if " and " in en and it.get("type") == "agree5":
            errs.append(f"{it['id']}: possibly double-barrelled; reword or justify")
    if not q.get("voluntary", False):
        errs.append("participation is not stated as voluntary")
    if q.get("min_cell", 0) < 10:
        errs.append("reporting minimum below 10")
    return {"ok": not errs, "errors": errs}


# ---- approvals and the dispatcher ---------------------------------------
APPROVAL_KEY = b"approval-service-demo-key"      # demo only; real keys live in a vault
DISPATCH_KEY = b"dispatcher-service-demo-key"    # separate credential, separate service


def sign_approval(cycle: Cycle, action: str, approver: str, role: str, ttl_s: int = 3600, now: float | None = None) -> dict:
    """Issued by the approval service after a person reviews the artefact."""
    now = now or time.time()
    body = {"cycle": cycle.cycle_id, "action": action, "artefact_hash": h(cycle.artefact), "state_version": cycle.version,
            "approver": approver, "role": role, "expires": now + ttl_s}
    sig = hmac.new(APPROVAL_KEY, json.dumps(body, sort_keys=True).encode(), "sha256").hexdigest()
    return {**body, "sig": sig}


class Dispatcher:
    def __init__(self, credential: bytes):
        if not hmac.compare_digest(credential, DISPATCH_KEY):
            raise PermissionError("dispatcher not authenticated")
        self.effects = []

    def execute(self, cycle: Cycle, action: str, approval: dict | None, actor: str, now: float | None = None,
                checks: dict | None = None) -> dict:
        now = now or time.time()
        if cycle.state in TERMINAL:
            return {"ok": False, "reason": "cycle closed"}
        key = (cycle.state, action)
        if action != "withdraw" and key not in TRANSITIONS:
            return {"ok": False, "reason": f"illegal transition from {cycle.state}"}
        role = TRANSITIONS[key][1] if action != "withdraw" else "withdraw"
        if actor.startswith("agent:"):
            return {"ok": False, "reason": "agents propose; they cannot approve, move state or dispatch"}
        if role is not None:
            if not approval:
                return {"ok": False, "reason": "approval required"}
            body = {k: v for k, v in approval.items() if k != "sig"}
            good = hmac.new(APPROVAL_KEY, json.dumps(body, sort_keys=True).encode(), "sha256").hexdigest()
            if not hmac.compare_digest(good, approval["sig"]):
                return {"ok": False, "reason": "approval signature invalid"}
            if approval["action"] != action or approval["cycle"] != cycle.cycle_id:
                return {"ok": False, "reason": "approval is for a different action"}
            if (role == "withdraw" and approval["role"] not in WITHDRAW_ROLES) or (role != "withdraw" and approval["role"] != role):
                return {"ok": False, "reason": f"needs role {role}"}
            if approval["approver"] == cycle.requester:
                return {"ok": False, "reason": "requester cannot approve own cycle"}
            if approval["artefact_hash"] != h(cycle.artefact):
                return {"ok": False, "reason": "artefact changed after approval"}
            if approval["state_version"] != cycle.version:
                return {"ok": False, "reason": "approval is stale (state moved on)"}
            if approval["expires"] < now:
                return {"ok": False, "reason": "approval expired"}
        if action == "approve_release" and not (checks or {}).get("disclosure_ok"):
            return {"ok": False, "reason": "disclosure check has not passed"}
        if action == "consultation_not_required" and set(cycle.countries) & {"DE", "NL", "ES", "FR", "AT", "IT", "BE"}:
            return {"ok": False, "reason": "consultation required in at least one country"}
        cycle.move(action, approval["approver"] if approval else actor)
        if action == "withdraw" or TRANSITIONS.get(key, (None, None, False))[2]:
            self.effects.append({"cycle": cycle.cycle_id, "effect": action})
        return {"ok": True, "state": cycle.state}
