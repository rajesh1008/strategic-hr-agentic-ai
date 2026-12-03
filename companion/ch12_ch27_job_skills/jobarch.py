"""Chapters 12 and 27 companion (R33): job architecture and point-factor evaluation, extending the D08 case.
Deterministic code. Inputs from D08 are the panel's factor points for the three Krakow roles; the grade bands
and everything else here are illustrative design choices, labelled as such. Not legal advice."""
from __future__ import annotations
import math, re
from collections import Counter
from dataclasses import dataclass, field

# --- 1. Families, levels and grades -------------------------------------------------
TRACKS = {"P": ["P1", "P2", "P3", "P4", "P5", "P6"], "M": ["M1", "M2", "M3", "M4", "M5"], "S": ["S1", "S2", "S3", "S4"]}
LEVEL_GRADES = {"S1": (3, 4), "S2": (4, 5), "S3": (5, 6), "S4": (6, 7), "P1": (5, 6), "P2": (6, 7), "P3": (7, 8),
                "P4": (8, 9), "P5": (9, 10), "P6": (10, 11), "M1": (7, 8), "M2": (8, 9), "M3": (9, 10), "M4": (10, 11), "M5": (11, 12)}

@dataclass
class Job:
    id: str; title: str; family: str; track: str; level: str; grade: int; jd_version: str
    codes: dict = field(default_factory=dict)

def validate_architecture(jobs: list[Job]) -> list[str]:
    """Structural rules a job catalogue must satisfy before anything (or anyone) reads it."""
    out = []
    for j in jobs:
        if j.level not in TRACKS.get(j.track, []): out.append(f"{j.id}: level {j.level} not on track {j.track}")
        lo, hi = LEVEL_GRADES.get(j.level, (None, None))
        if lo is not None and not lo <= j.grade <= hi: out.append(f"{j.id}: grade {j.grade} outside {j.level} range {lo}-{hi}")
        if not j.jd_version: out.append(f"{j.id}: no approved job description version")
    seen = {}
    for j in jobs:
        k = (j.family, j.title.casefold().strip())
        if k in seen and seen[k].level != j.level: out.append(f"{j.id}: same title as {seen[k].id} in {j.family} at a different level")
        seen.setdefault(k, j)
    return out

# --- 2. Point-factor evaluation and equal value -------------------------------------
FACTORS = {"skills": 0.35, "effort": 0.20, "responsibility": 0.30, "working_conditions": 0.15}   # D08 weights
MAX_POINTS = 1000; DEGREES = 6

def degree_points(factor: str, degree: int) -> int:
    """Points for a degree on a factor: linear in degree, scaled by the factor weight (a common design)."""
    if not 1 <= degree <= DEGREES: raise ValueError(f"degree {degree} outside 1-{DEGREES}")
    return round(FACTORS[factor] * MAX_POINTS * degree / DEGREES)

def panel_consensus(scores: list[dict[str, int]], max_spread: int = 1) -> dict:
    """Median degree per factor from independent scorers; a spread above max_spread goes back to the panel."""
    out, disputes = {}, []
    for f in FACTORS:
        ds = sorted(s[f] for s in scores)
        if ds[-1] - ds[0] > max_spread: disputes.append(f)
        out[f] = ds[len(ds) // 2]
    return {"degrees": out, "disputes": disputes, "points": {f: degree_points(f, d) for f, d in out.items()}}

def total(points: dict[str, int]) -> int:
    missing = set(FACTORS) - set(points)
    if missing: raise ValueError(f"missing factors {sorted(missing)}")
    return sum(points[f] for f in FACTORS)

BANDS = [(300, 349, 6), (350, 399, 7), (400, 449, 8), (450, 499, 9)]   # illustrative 50-point bands

def grade_for(points: int, bands=BANDS) -> int:
    for lo, hi, g in bands:
        if lo <= points <= hi: return g
    raise ValueError(f"{points} points outside the grade structure")

def equal_value(a: int, b: int, tol_pct: float = 2.0) -> bool:
    """Treat two jobs as candidates for equal value when totals are within tol_pct of the higher. A screen, not a finding."""
    return abs(a - b) <= max(a, b) * tol_pct / 100

def compare_schemes(old: dict[str, int], new: dict[str, int], female_share: dict[str, float], bands=BANDS) -> list[dict]:
    rows = []
    for job in new:
        go, gn = grade_for(old[job], bands), grade_for(new[job], bands)
        rows.append({"job": job, "old": old[job], "new": new[job], "old_grade": go, "new_grade": gn,
                     "moved": gn != go, "female_share": female_share.get(job)})
    return rows

# --- 3. Job-description normalisation and matching ----------------------------------
ABBR = {"sr": "senior", "jr": "junior", "mgr": "manager", "hr": "human resources", "eng": "engineer", "dev": "developer",
        "comp": "compensation", "ben": "benefits", "spec": "specialist", "admin": "administrator", "ops": "operations"}
BOILER = [r"equal opportunity employer.*", r"we offer .*benefits.*", r"apply now.*", r"about us:.*"]
LEVEL_WORDS = {"junior": "P1", "associate": "P2", "senior": "P4", "lead": "P5", "principal": "P6", "head": "M4", "director": "M4"}
STOP = set("a an and the of to in for with on by or as at from is are be this that will our your you we it its into".split())

def normalise_jd(text: str) -> dict:
    """Deterministic clean-up: lower-case, strip boilerplate, expand abbreviations, separate level cues."""
    t = text.casefold()
    for b in BOILER: t = re.sub(b, " ", t)
    t = re.sub(r"[^a-z0-9\s-]", " ", t)
    words = [ABBR.get(w, w) for w in t.split()]
    words = " ".join(words).split()
    level_cues = sorted({LEVEL_WORDS[w] for w in words if w in LEVEL_WORDS})
    tokens = [w for w in words if w not in STOP and w not in LEVEL_WORDS and len(w) > 2]
    return {"tokens": tokens, "level_cues": level_cues}

def _tfidf(docs: list[list[str]]) -> list[dict[str, float]]:
    n = len(docs); df = Counter(w for d in docs for w in set(d))
    out = []
    for d in docs:
        tf = Counter(d); v = {w: (c / len(d)) * (math.log((1 + n) / (1 + df[w])) + 1) for w, c in tf.items()} if d else {}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        out.append({w: x / norm for w, x in v.items()})
    return out

def match(jd_tokens: list[str], benchmarks: dict[str, list[str]], threshold: float = 0.30, margin: float = 0.05) -> dict:
    """Lexical baseline: TF-IDF cosine to each benchmark description. Proposes; never decides.
    Auto-proposal only when the best score clears the threshold AND beats the runner-up by the margin."""
    ids = list(benchmarks); vecs = _tfidf([jd_tokens] + [benchmarks[i] for i in ids])
    q = vecs[0]; sims = sorted(((sum(q.get(w, 0) * x for w, x in v.items()), i) for v, i in zip(vecs[1:], ids)), reverse=True)
    top = [(i, round(s, 3)) for s, i in sims[:3]]
    ok = top and top[0][1] >= threshold and (len(top) < 2 or top[0][1] - top[1][1] >= margin)
    return {"top3": top, "route": "PROPOSE_TO_ANALYST" if ok else "ANALYST_QUEUE"}

# --- 4. Occupation taxonomy crosswalk -----------------------------------------------
# Codes checked for this edition against O*NET OnLine and the ESCO API (1 Dec 2026). NCO-2015 is recorded only at the
# four-digit unit group, carried from ISCO-08 and marked unverified at eight digits.
CROSSWALK = {
 "software developer": {"onet": "15-1252.00", "soc2018": "15-1252", "isco08": "2512", "esco": "2512.3",
     "esco_uri": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1", "nco2015_unit": "2512", "nco_8digit": None, "quality": "exact"},
 "payroll clerk": {"onet": "43-3051.00", "soc2018": "43-3051", "isco08": "4313", "esco": "4313.1",
     "esco_uri": "http://data.europa.eu/esco/occupation/ade351da-7bda-424e-8682-bbdcab2a25be", "nco2015_unit": "4313", "nco_8digit": None, "quality": "exact"},
 "compensation and benefits specialist": {"onet": "13-1141.00", "soc2018": "13-1141", "isco08": "2423", "esco": "2423.3",
     "esco_uri": "http://data.europa.eu/esco/occupation/d3e32e5e-7f24-48e3-b939-e4f800eb62fb", "nco2015_unit": "2423", "nco_8digit": None,
     "quality": "close: nearest ESCO occupation returned for 'remuneration manager' was 'human resources officer'; analyst to confirm"},
}

def check_crosswalk(row: dict) -> list[str]:
    """Internal consistency between systems; it cannot prove the occupation is right for the job."""
    f = []
    if not row["onet"].startswith(row["soc2018"]): f.append("O*NET code does not extend the SOC code")
    if not re.fullmatch(r"\d{2}-\d{4}\.\d{2}", row["onet"]): f.append("O*NET code malformed")
    if not row["esco"].split(".")[0] == row["isco08"]: f.append("ESCO occupation not under the ISCO unit group")
    if row["nco2015_unit"] != row["isco08"]: f.append("NCO unit group differs from ISCO; check NCO-2015 directly")
    if row.get("nco_8digit") is None: f.append("NCO eight-digit code not verified")
    if not str(row.get("quality", "")).startswith("exact"): f.append("mapping quality below exact: " + str(row.get("quality")))
    return f
