"""Chapter 27 companion (R33): skills graph with proficiency, evidence provenance, expiry,
governed inference and employee correction. Deterministic; synthetic data; no model calls."""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

LEVELS = {1: "aware", 2: "working", 3: "practitioner", 4: "expert"}
RANK = {"assessment": 4, "certification": 4, "manager_confirmed": 3, "self_declared": 2, "inferred": 0}
ALLOWED_INFERENCE_SOURCES = {"completed_course", "project_record", "certification_feed", "job_history"}
FORBIDDEN_SOURCES = {"email_content", "chat_content", "keystrokes", "screen_activity", "calendar_detail", "badge_location"}
REVIEW_MONTHS = {"fast": 24, "stable": 60}

@dataclass(frozen=True)
class Evidence:
    person: str; skill: str; level: int; source: str; ref: str; observed: date
    valid_until: date | None = None; status: str = "active"; by: str = ""

@dataclass
class Store:
    skills: dict                      # skill id -> {"label", "pace", "esco_uri"}
    evidence: list = field(default_factory=list)
    log: list = field(default_factory=list)
    suppressed: dict = field(default_factory=dict)   # (person, skill) -> date until which an inference is suppressed

    def add(self, e: Evidence, actor: str):
        if e.level not in LEVELS: raise ValueError("level must be 1-4")
        if e.source not in RANK: raise ValueError(f"unknown source {e.source}")
        if e.skill not in self.skills: raise ValueError(f"unknown skill {e.skill}")
        self.evidence.append(e); self.log.append(("add", actor, e.person, e.skill, e.source, e.ref))

def freshness(e: Evidence, pace: str, today: date) -> str:
    if e.valid_until is not None: return "current" if today <= e.valid_until else "expired"
    return "current" if today <= e.observed + timedelta(days=round(REVIEW_MONTHS[pace] * 30.44)) else "stale"

def current_level(st: Store, person: str, skill: str, today: date) -> dict:
    """The level a person is recorded as holding: best current, non-inferred evidence by source rank, then recency.
    Stale evidence is shown but not counted; expired certifications are not counted; inferences never count."""
    pace = st.skills[skill]["pace"]
    ev = [e for e in st.evidence if e.person == person and e.skill == skill and e.status == "active"]
    counted = [e for e in ev if e.source != "inferred" and freshness(e, pace, today) == "current"]
    if not counted:
        return {"level": None, "label": "not recorded", "provenance": [], "review": [e.ref for e in ev if e.source != "inferred"]}
    best = max(counted, key=lambda e: (RANK[e.source], e.observed, e.level))
    return {"level": best.level, "label": LEVELS[best.level], "provenance": [best.source, best.ref, best.observed.isoformat()],
            "review": [e.ref for e in ev if e.source != "inferred" and freshness(e, pace, today) != "current"]}

def infer(st: Store, person: str, skill: str, level: int, signals: list[dict], today: date) -> Evidence | str:
    """Governed inference: only allowed sources, each quoted; result is a proposal the employee sees first."""
    bad = [s["source"] for s in signals if s["source"] in FORBIDDEN_SOURCES or s["source"] not in ALLOWED_INFERENCE_SOURCES]
    if bad: return f"REFUSED: source(s) not allowed for inference: {sorted(set(bad))}"
    if not signals: return "REFUSED: no evidence"
    if st.suppressed.get((person, skill), date.min) > today: return "SUPPRESSED: employee declined this suggestion"
    e = Evidence(person, skill, level, "inferred", "; ".join(s["ref"] for s in signals), today, status="proposed", by="inference-service")
    st.evidence.append(e); st.log.append(("propose", "inference-service", person, skill, e.ref))
    return e

def respond(st: Store, e: Evidence, actor: str, action: str, today: date, level: int | None = None) -> Evidence:
    """Only the employee concerned may accept, correct or decline an inferred skill."""
    if actor != e.person: raise PermissionError("only the employee can respond to a suggestion about themselves")
    if e.status != "proposed": raise ValueError("not a pending suggestion")
    st.evidence.remove(e)
    if action == "decline":
        st.suppressed[(e.person, e.skill)] = today + timedelta(days=365)
        new = replace(e, status="declined")
    elif action in ("accept", "correct"):
        new = Evidence(e.person, e.skill, level if action == "correct" else e.level, "self_declared",
                       f"accepted suggestion [{e.ref}]", today, by=actor)
    else: raise ValueError(action)
    st.evidence.append(new); st.log.append((action, actor, e.person, e.skill, e.ref)); return new

def dispute(st: Store, e: Evidence, actor: str, reason: str) -> dict:
    """An employee may dispute evidence recorded by someone else; it is flagged for review, never overwritten."""
    if actor != e.person: raise PermissionError("only the employee concerned can dispute")
    st.log.append(("dispute", actor, e.person, e.skill, e.ref, reason))
    return {"skill": e.skill, "ref": e.ref, "status": "UNDER_REVIEW", "reviewer": "skills owner (not the recording manager)"}

def gaps(st: Store, person: str, requirements: dict[str, int], today: date) -> list[dict]:
    out = []
    for skill, need in requirements.items():
        cur = current_level(st, person, skill, today)
        if cur["level"] is None or cur["level"] < need:
            out.append({"skill": skill, "need": need, "have": cur["level"], "review": cur["review"]})
    return out
