"""Organisation design as a voice question: spans and layers, decision rights, team-level
dependencies and consultation triggers (Chapter 32). Aggregate outputs only."""
import random, statistics
from collections import defaultdict

# ---------- spans and layers ----------
def build_tree(seed: int, units: dict[str, tuple[int, int]]) -> list[dict]:
    """units: name -> (front-line staff, team-leader span target). Returns positions, not people."""
    rnd = random.Random(seed); pos = []
    for u, (staff, span) in units.items():
        head = f"{u}/head"; pos.append({"id": head, "unit": u, "mgr": None})
        n_tl = max(1, round(staff / span))
        n_area = max(1, round(n_tl / 4))
        areas = [f"{u}/area{i}" for i in range(n_area)]
        for a in areas:
            pos.append({"id": a, "unit": u, "mgr": head})
        tls = [f"{u}/tl{i}" for i in range(n_tl)]
        for i, t in enumerate(tls):
            pos.append({"id": t, "unit": u, "mgr": areas[i % n_area]})
        for k in range(staff):
            j = min(n_tl - 1, int(rnd.random() * n_tl))
            pos.append({"id": f"{u}/s{k}", "unit": u, "mgr": tls[j]})
    return pos


def spans_layers(pos: list[dict], narrow: int = 4) -> dict:
    kids = defaultdict(list)
    for p in pos:
        if p["mgr"]:
            kids[p["mgr"]].append(p["id"])
    depth = {}
    by_id = {p["id"]: p for p in pos}
    def d(i):
        if i not in depth:
            m = by_id[i]["mgr"]; depth[i] = 1 if m is None else d(m) + 1
        return depth[i]
    out = {}
    for u in sorted({p["unit"] for p in pos}):
        mgrs = [p["id"] for p in pos if p["unit"] == u and kids.get(p["id"])]
        spans = [len(kids[m]) for m in mgrs]
        out[u] = {"positions": sum(p["unit"] == u for p in pos), "managers": len(mgrs),
                  "median_span": statistics.median(spans), "narrow_share": round(sum(s < narrow for s in spans) / len(spans), 3),
                  "layers": max(d(p["id"]) for p in pos if p["unit"] == u)}
    return out


def remove_layer(pos: list[dict], unit: str, level_prefix: str) -> list[dict]:
    """Remove one management level in a unit: its reports move to the removed manager's manager."""
    gone = {p["id"]: p["mgr"] for p in pos if p["unit"] == unit and p["id"].startswith(f"{unit}/{level_prefix}")}
    return [dict(p, mgr=gone.get(p["mgr"], p["mgr"])) for p in pos if p["id"] not in gone]

# ---------- decision rights ----------
FORBIDDEN_FOR_AGENT = {"decide", "approve", "select", "dispatch"}

def check_rights(matrix: list[dict]) -> list[str]:
    out = []
    for row in matrix:
        deciders = [r for r, v in row["roles"].items() if v == "decide"]
        if len(deciders) != 1:
            out.append(f"DR-1 {row['decision']}: {len(deciders)} deciders")
        for r, v in row["roles"].items():
            if r.startswith("agent") and v in FORBIDDEN_FOR_AGENT:
                out.append(f"DR-2 {row['decision']}: agent holds '{v}'")
        if row.get("touches_people") and not any(v in ("consult", "consent", "bargain", "inform") for r, v in row["roles"].items() if r.startswith("rep")):
            out.append(f"DR-3 {row['decision']}: no representative role recorded")
    return out

# ---------- team-level dependency survey (instead of metadata network analysis) ----------
REFUSED_FIELDS = {"sender", "recipient", "email_to", "email_from", "chat_with", "calendar_with", "person_id"}

def team_dependencies(responses: list[dict], min_cell: int = 10) -> dict:
    """Each response: {'team': T, 'depends_on': [teams]} from a voluntary survey question.
    Counts distinct respondents per team pair; hides pairs under min_cell; keeps no edge per person."""
    for r in responses:
        bad = REFUSED_FIELDS & set(r)
        if bad:
            raise ValueError(f"refused: individual communication fields {sorted(bad)}")
    cnt = defaultdict(int); base = defaultdict(int)
    for r in responses:
        base[r["team"]] += 1
        for t in set(r["depends_on"]):
            if t != r["team"]:
                cnt[(r["team"], t)] += 1
    shown = {k: v for k, v in cnt.items() if v >= min_cell and base[k[0]] >= min_cell}
    return {"pairs_shown": dict(sorted(shown.items())), "pairs_hidden": len(cnt) - len(shown),
            "teams_below_min": sorted(t for t, n in base.items() if n < min_cell)}

# ---------- consultation triggers ----------
def triggers(change: dict) -> list[tuple[str, str, str, str]]:
    """(jurisdiction, trigger, kind, source). A list for counsel to confirm, not a conclusion."""
    j, out = change["juris"], []
    if j == "UK":
        if change.get("dismissals_proposed", 0) >= 20:
            out.append(("UK", "collective consultation (TULRCA s.188): 20+ proposed dismissals at one establishment", "enacted", "R-263"))
        if change.get("ice_arrangement"):
            out.append(("UK", "information and consultation arrangement (ICE Regulations)", "enacted", "R-577"))
        if change.get("ai_step") and change.get("tech_schedule"):
            out.append(("UK", "technology schedule: 60 days' notice and the pack", "hypothetical", "Chapter 32"))
    if j == "DE":
        if change.get("voting_employees", 0) > 20 and change.get("kind") in ("organisation", "new_methods"):
            out.append(("DE", "Betriebsaenderung (BetrVG s.111 nos. 4-5) if substantial disadvantages are possible", "enacted", "R-644"))
        if change.get("monitoring_capable"):
            out.append(("DE", "co-determination over a technical system suitable for monitoring (s.87(1) no. 6)", "enacted", "R-030"))
        if change.get("transfers"):
            out.append(("DE", "each transfer (Versetzung) needs the council's participation (s.99)", "enacted", "R-644"))
    if j == "IN":
        if change.get("third_schedule_items"):
            items = ", ".join(str(i) for i in change["third_schedule_items"])
            out.append(("IN", f"21 days' notice of change to affected workers (IR Code s.40; Third Schedule items {items})", "enacted", "R-647"))
    if j == "US":
        if change.get("union"):
            out.append(("US", "bargain over effects; decision itself depends on the facts (First National Maintenance)", "enacted", "R-259"))
        if change.get("side_letter") and change.get("toward_automation"):
            out.append(("US", "side letter: the local's agreement for any move toward automation", "hypothetical", "Chapter 32"))
    if j == "NL":
        out.append(("NL", "works council advice right on reorganisation: not read at source for this edition", "unverified", "-"))
    return out
