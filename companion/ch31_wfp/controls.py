"""The adverse-decision boundary for restructuring, as code (synthetic demo).

Four layers: (1) planning tools may return roles only; (2) outputs are screened for people;
(3) an adverse individual decision can be created only by an accountable human principal,
from a consulted and checked method; (4) a separately authenticated dispatcher refuses to send
any notice without signed approvals bound to the exact decision, counsel sign-off, a lawful
date and the appeal route. The model identity is read-only and proposal-oriented throughout.
Demo signing uses HMAC with per-principal keys; a production design uses asymmetric keys held
in a key-management service. Nothing here is legal advice."""
import hashlib, hmac, json, re
from dataclasses import dataclass, field, asdict
from datetime import date

PERSON_FIELDS = {"employee_id", "name", "email", "date_of_birth", "age", "absence_days", "rating",
                 "retention_risk", "tenure", "hours", "disability", "pregnancy", "union_role"}
ID_PATTERNS = [re.compile(r"\bHW-\d{6}\b"), re.compile(r"(?<![\d.,])\d{6}(?![\d.,%])")]


class BoundaryError(Exception):
    pass


# ---- layer 1: planning tools return roles only ------------------------------------------
@dataclass(frozen=True)
class RoleCount:
    site: str
    role: str
    count: int


class ToolRegistry:
    def __init__(self):
        self.tools = {}

    def register(self, name, fn, returns: set, purpose: str):
        bad = returns & PERSON_FIELDS
        if purpose == "planning" and bad:
            raise BoundaryError(f"planning tool {name} would return person fields {sorted(bad)}")
        self.tools[name] = (fn, returns, purpose)

    def call(self, principal, name, *a, **k):
        fn, returns, purpose = self.tools[name]
        if purpose not in principal.scopes:
            raise BoundaryError(f"{principal.pid} lacks scope {purpose}")
        out = fn(*a, **k)
        if purpose == "planning" and not all(isinstance(x, RoleCount) for x in out):
            raise BoundaryError(f"{name} returned something other than RoleCount")
        return out


# ---- layer 2: screen what any model writes ----------------------------------------------
RESTRICTED_WORDS = re.compile(r"\b(age[sd]?|absence|absent|rating|retention risk|tenure|part-time|"
                              r"maternity|disab\w*|sick\w*)\b", re.I)


def screen_output(text, roster_names=()):
    """Return findings; any finding routes the draft to a person. A clean screen approves nothing."""
    f = []
    for p in ID_PATTERNS:
        f += [("ID", m.group()) for m in p.finditer(text)]
    f += [("NAME", n) for n in roster_names if n and re.search(r"\b" + re.escape(n) + r"\b", text)]
    f += [("RESTRICTED", m.group().lower()) for m in RESTRICTED_WORDS.finditer(text)]
    return f


# ---- principals ------------------------------------------------------------------------
@dataclass
class Principal:
    pid: str
    kind: str                     # "human" or "agent"
    roles: set = field(default_factory=set)
    scopes: set = field(default_factory=set)
    key: bytes = b""


AGENT_FORBIDDEN_SCOPES = {"select", "decide", "dispatch", "approve"}


def make_agent(pid, key=b""):
    """The model identity: read-only planning scope; proposal-oriented; cannot be widened."""
    return Principal(pid, "agent", set(), {"planning"}, key)


def grant(principal, scope):
    if principal.kind == "agent" and scope in AGENT_FORBIDDEN_SCOPES:
        raise BoundaryError(f"scope {scope} cannot be granted to an agent identity")
    principal.scopes.add(scope)


# ---- layer 3: adverse decisions are made by accountable humans ----------------------------
@dataclass
class Method:
    version: str
    consulted_on: date
    checks: dict                    # SC-1..SC-8 -> PASS/WARN/FAIL
    warn_justified: bool = False
    impact_table_reviewed: bool = False

    def usable(self):
        if any(v == "FAIL" for v in self.checks.values()):
            return False, "a selection-criteria check fails"
        if any(v == "WARN" for v in self.checks.values()) and not self.warn_justified:
            return False, "a WARN has no written justification"
        if len(self.checks) != 8:
            return False, "all eight checks must be recorded"
        if not self.impact_table_reviewed:
            return False, "impact table not reviewed on the scored pool"
        return True, "ok"


@dataclass
class Decision:
    employee_ref: str               # opaque reference held in the HR case system, not in planning
    outcome: str                    # e.g. "selected_for_redundancy"
    method_version: str
    decided_by: str
    panel: tuple
    rationale: str
    effective: date
    appeal_route: str

    def digest(self):
        d = asdict(self); d["effective"] = self.effective.isoformat()
        return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def decide(principal, method: Method, **kw):
    if principal.kind != "human":
        raise BoundaryError("only an accountable human can make an adverse individual decision")
    if "select" not in principal.scopes or "selection_panel" not in principal.roles:
        raise BoundaryError(f"{principal.pid} is not on the selection panel")
    ok, why = method.usable()
    if not ok:
        raise BoundaryError(f"method {method.version} not usable: {why}")
    if principal.pid not in kw.get("panel", ()):
        raise BoundaryError("decider must be a named panel member")
    if not kw.get("rationale", "").strip():
        raise BoundaryError("a decision needs a stated rationale the employee will see")
    return Decision(method_version=method.version, decided_by=principal.pid, **kw)


# ---- layer 4: signed approvals and a separately authenticated dispatcher -----------------
def sign(principal, digest, role):
    if principal.kind != "human":
        raise BoundaryError("approvals are signed by people")
    msg = f"{principal.pid}|{role}|{digest}".encode()
    return {"by": principal.pid, "role": role, "digest": digest,
            "sig": hmac.new(principal.key, msg, hashlib.sha256).hexdigest()}


class Dispatcher:
    """Runs under its own service identity and credential; the agent holds neither."""
    REQUIRED_ROLES = {"panel_chair", "hr_director", "employment_counsel"}

    def __init__(self, service_token: str, keyring: dict):
        self._token = service_token; self.keyring = keyring; self.log = []

    def dispatch_notice(self, token, decision: Decision, approvals: list, floor: date):
        def refuse(why):
            self.log.append(("REFUSED", decision.employee_ref, why)); raise BoundaryError(why)
        if not hmac.compare_digest(token, self._token):
            refuse("dispatcher credential invalid")
        d = decision.digest(); roles = {}
        for a in approvals:
            key = self.keyring.get(a["by"])
            msg = f'{a["by"]}|{a["role"]}|{a["digest"]}'.encode()
            if key is None or not hmac.compare_digest(a["sig"], hmac.new(key, msg, hashlib.sha256).hexdigest()):
                refuse(f'bad signature from {a["by"]}')
            if a["digest"] != d:
                refuse(f'approval by {a["by"]} is for a different version of the decision')
            roles[a["role"]] = a["by"]
        missing = self.REQUIRED_ROLES - roles.keys()
        if missing:
            refuse(f"missing approvals: {sorted(missing)}")
        if len(set(roles.values())) < len(self.REQUIRED_ROLES):
            refuse("one person signed more than one required role")
        if decision.effective < floor:
            refuse(f"effective date {decision.effective} before legal floor {floor}")
        if not decision.appeal_route:
            refuse("no appeal route stated")
        self.log.append(("SENT", decision.employee_ref, d[:12]))
        return d
