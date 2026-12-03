"""R34 additions to the Chapter 12 / Chapter 27 companion (synthetic data, deterministic, no model calls).

1. Mapping an acquired company's jobs and skills onto the acquirer's architecture and skills ontology.
2. A mobility and succession worked case on the R33 skills graph (skills.py), employee opt-in first.
3. NCO-2015 eight-digit candidates retrieved from the Directorate General of Employment (1 Dec 2026).
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date
import re
from jobarch import normalise_jd, match
from skills import Store, Evidence, current_level, gaps, LEVELS

# ---- 1. M&A job mapping ------------------------------------------------------------
LEVEL_MAP = {"B1": "P1", "B2": "P2", "B3": "P3", "B4": "P4", "BL": "M2"}   # proposed by reward; panel approves


def map_jobs(acquired: list[dict], benchmarks: dict[str, list[str]], bm_to_job: dict[str, str]) -> list[dict]:
    """Propose an acquirer job and level for each acquired job; never decide.

    A row is PROPOSED only if the matcher clears its threshold and margin AND
    the acquired level translates; everything else goes to the analyst queue
    with the reason. Incumbent counts travel with the row so the panel sees
    who is affected.
    """
    out = []
    for j in acquired:
        n = normalise_jd(j["description"]); m = match(n["tokens"], benchmarks)
        level = LEVEL_MAP.get(j["level"])
        reasons = []
        if m["route"] != "PROPOSE_TO_ANALYST":
            reasons.append("no clear benchmark match")
        if level is None:
            reasons.append(f"acquired level {j['level']} has no agreed translation")
        if n["level_cues"] and level and level not in n["level_cues"] and not level.startswith("M"):
            reasons.append(f"title cue {n['level_cues']} conflicts with level {level}")
        bm = m["top3"][0][0] if m["top3"] else None
        out.append({"acquired": j["id"], "title": j["title"], "incumbents": j["incumbents"], "proposed_job": bm_to_job.get(bm) if not reasons else None,
                    "proposed_level": level if not reasons else None, "top3": m["top3"], "status": "PROPOSED" if not reasons else "ANALYST_QUEUE",
                    "reasons": reasons})
    return out


def conflicts(rows: list[dict], acquired: list[dict]) -> list[dict]:
    """Many-to-one mappings that merge jobs on different acquired grades are
    flagged: the merge may be right, but it may also hide a difference in
    value or compress pay, so the panel must look."""
    grade = {j["id"]: j["grade"] for j in acquired}
    by = defaultdict(list)
    for r in rows:
        if r["status"] == "PROPOSED":
            by[(r["proposed_job"], r["proposed_level"])].append(r["acquired"])
    return [{"target": k, "acquired": v, "grades": sorted({grade[a] for a in v})} for k, v in by.items()
            if len({grade[a] for a in v}) > 1]


def pay_check(rows: list[dict], pay: dict[str, list[float]], ranges: dict[str, tuple[float, float]]) -> list[dict]:
    """Compare incumbents' pay with the target range. Flags only: nobody's pay
    is changed by this function. Above maximum -> protect (red-circle) review;
    below minimum -> step-up review."""
    out = []
    for r in rows:
        if r["status"] != "PROPOSED":
            continue
        lo, hi = ranges[r["proposed_level"]]
        above = sum(p > hi for p in pay[r["acquired"]]); below = sum(p < lo for p in pay[r["acquired"]])
        if above or below:
            out.append({"acquired": r["acquired"], "level": r["proposed_level"], "above_max": above, "below_min": below})
    return out


def map_skills(acquired: list[dict], ours: dict[str, dict]) -> list[dict]:
    """Map acquired skill labels into the acquirer's ontology.
    Exact ESCO URI -> MAPPED; same normalised label -> PROPOSED; else QUEUE.
    Two acquired skills may map to one of ours; one of ours is never split
    or merged automatically."""
    by_uri = {v["esco_uri"]: k for k, v in ours.items() if v.get("esco_uri")}
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.casefold()).strip()
    by_label = {norm(v["label"]): k for k, v in ours.items()}
    out = []
    for s in acquired:
        if s.get("esco_uri") and s["esco_uri"] in by_uri:
            out.append({"acquired": s["label"], "ours": by_uri[s["esco_uri"]], "status": "MAPPED", "basis": "ESCO URI"})
        elif norm(s["label"]) in by_label:
            out.append({"acquired": s["label"], "ours": by_label[norm(s["label"])], "status": "PROPOSED", "basis": "label"})
        else:
            out.append({"acquired": s["label"], "ours": None, "status": "QUEUE", "basis": "no match"})
    return out


# ---- 2. Mobility and succession on the skills graph ---------------------------------
def readiness(gs: list[dict]) -> str:
    if not gs:
        return "ready now"
    if len(gs) <= 2 and all(g["have"] is not None and g["need"] - g["have"] <= 1 for g in gs):
        return "ready with development (6-12 months)"
    return "longer-term development"


def mobility_shortlist(st: Store, people: list[str], requirements: dict[str, int], open_to_moves: dict[str, bool], today: date) -> list[dict]:
    """Only people who have said they are open to moves are considered. Uses
    recorded skill levels only: inferred skills, performance ratings and any
    'flight risk' are not inputs. Stale evidence is listed for the employee
    to refresh, not counted."""
    out = []
    for p in people:
        if not open_to_moves.get(p, False):
            continue
        gs = gaps(st, p, requirements, today)
        out.append({"person": p, "readiness": readiness(gs), "gaps": [(g["skill"], g["have"], g["need"]) for g in gs],
                    "refresh": sorted({r for g in gs for r in g["review"]}),
                    "evidence": {s: current_level(st, p, s, today)["provenance"][:1] for s in requirements if current_level(st, p, s, today)["level"]}})
    order = {"ready now": 0, "ready with development (6-12 months)": 1, "longer-term development": 2}
    return sorted(out, key=lambda r: (order[r["readiness"]], len(r["gaps"]), r["person"]))


def succession_slate(shortlist: list[dict], max_per_band: int = 3) -> dict:
    """A slate for the talent panel, not a decision. If nobody is ready now
    the slate says so, and an interim-cover plan is required."""
    slate = defaultdict(list)
    for r in shortlist:
        if len(slate[r["readiness"]]) < max_per_band:
            slate[r["readiness"]].append(r["person"])
    return {"slate": dict(slate), "interim_cover_required": not slate.get("ready now"), "decided_by": "talent panel (named members), with reasons recorded"}


def my_matches(st: Store, person: str, roles: dict[str, dict[str, int]], today: date, max_gaps: int = 2) -> list[dict]:
    """The employee's own view: roles within reach and what would close the gap."""
    out = []
    for role, req in roles.items():
        gs = gaps(st, person, req, today)
        if len(gs) <= max_gaps:
            out.append({"role": role, "readiness": readiness(gs), "to_close": [(g["skill"], g["have"], g["need"]) for g in gs]})
    return out


# ---- 3. NCO-2015 candidates (retrieved from dge.gov.in/nat on 1 Dec 2026) ------------------
NCO2015 = {
    "payroll clerk": {"candidates": [("4313.0101", "Accounts Clerk/Accounts Executive (Payroll)")], "family": "Payroll Clerks",
                      "status": "retrieved; single candidate; analyst confirms against the job"},
    "software developer": {"candidates": [("2512.0201", "Software Engineer"), ("2512.0204", "Software Developer – Application Development"),
                                           ("2512.0301", "Software Developer – Product Development and Delivery")],
                           "family": "Software Developers", "status": "retrieved; several candidates; analyst chooses per job"},
    "compensation and benefits specialist": {"candidates": [("2423.9900", "Personal and Careers Professionals, Other")],
                                             "family": "Personal and Careers Professionals",
                                             "status": "retrieved; no specific occupation in the family listing; residual code only"},
}


def check_nco(row: dict, isco_unit: str) -> list[str]:
    f = []
    for code, _ in row["candidates"]:
        if not re.fullmatch(r"\d{4}\.\d{4}", code):
            f.append(f"{code}: not in NCO-2015 eight-digit form")
        if code[:4] != isco_unit:
            f.append(f"{code}: unit group differs from ISCO-08 {isco_unit}")
    if len(row["candidates"]) > 1:
        f.append("more than one candidate: analyst must choose")
    if row["candidates"][0][0].endswith("9900"):
        f.append("residual 'other' code: record why no specific occupation fits")
    return f
