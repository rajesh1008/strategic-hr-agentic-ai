"""Synthetic fixtures for the Chapter 36 additions (seed 20261201; no model is called).

Everything here is synthetic. Figures quoted from the chapter (the 412, the four measured numbers,
the 37 reversed bank changes and so on) are the book's synthetic Hartwell figures; every other
number (denominators, quarterly series, the employee file) was set for this edition and is labelled
synthetic wherever it is printed."""
import datetime as dt
import random

SEED = 20261201

# ---------- board pack (Chapter 36 July 2028 pack; ten of the thirteen numbers the chapter names) ----------
BASE_CASE_WEIGHT = {"measured": 1.0, "tested": 0.0, "shadow": 0.0, "demonstrated": 0.0, "claimed": 0.0}
PACK_NUMBERS = [
    # id, label, status, record id, owner
    ("N01", "consequential decisions without a named human, 412 to 0", "measured", "ch01/named_human", "Claire Whitfield"),
    ("N02", "Quayfen seats 450 to 370 by March 31, 2028, 0 forced exits", "measured", "rec/quayfen_seats", "Megan Hale"),
    ("N03", "37 duplicate bank changes reversed, 37 paid on payday", "measured", "ch23/inc_2027_031", "Megan Hale"),
    ("N04", "D-01 29.8%", "measured", "rec/d01", "Tom Reilly"),
    ("N05", "Australia formats 84.8% completion", "synthetic", "rec/au_formats", "Tom Reilly"),
    ("N06", "7.7 resignations avoided per 100 raises", "synthetic", "rec/retention_test", "Tom Reilly"),
    ("N07", "Takefen screening time cut 24% (claim 70%)", "tested", "rec/takefen_rerun", "Daniel Brooks"),
    ("N08", "retention add-on 95% accurate", "claimed", "rec/addon_claim", "Tom Reilly"),
    ("N09", "advanced candidates lost before day one 53.7% to 33.6%", "projection", "ch24/hire_path", "Daniel Brooks"),
    ("N10", "103,200 HR hours redeployed", "claimed", "ch02/redeploy_plan", "Claire Whitfield"),
]
# record contents at the time the pack was frozen (synthetic stand-ins for the run records)
RECORDS = {rid: f"{rid}|{label}|frozen 2028-07-11" for _, label, _, rid, _ in PACK_NUMBERS}
FROZEN = "2028-07-11"
# after the freeze, the Australia formats run was repeated and its record changed (synthetic)
RECORDS_AT_MEETING = dict(RECORDS, **{"rec/au_formats": "rec/au_formats|Australia formats 83.9% completion|rerun 2028-07-14"})
PAGES_REQUIRED = ("named_human_scope", "results", "in_progress", "incidents", "refusals", "open_items", "questions")
INCIDENTS_SEV2 = [{"id": "INC-2027-031", "targets": 9, "met": 8, "missed": ["T1 first harm to detection within 4 hours"]}]

# ---------- what a zero is worth (synthetic denominators set for this edition) ----------
ZERO_START = dt.date(2027, 2, 8)             # first week after the February 5 to 8, 2027 weekend
ZERO_END = dt.date(2028, 6, 26)              # last full week before June 30, 2028
IN_SCOPE_PER_WEEK = 1450                     # consequential decisions a week in the two systems in scope (synthetic)
OUT_OF_SCOPE_PER_WEEK = 2300                 # estimated from system logs for the three promised systems (synthetic, not counted)
TARGET_RATE = 1 / 10000                      # the rate the board wants ruled out (synthetic choice)

# ---------- when a count is a signal: readback-mismatch reversals per quarter (synthetic) ----------
QUARTERS = ["2027Q1", "2027Q2", "2027Q3", "2027Q4", "2028Q1", "2028Q2"]
ACTIONS = [41000, 48000, 55000, 61000, 66000, 70000]   # controlled actions by agents in the quarter
REVERSALS = [9, 12, 11, 52, 14, 13]                    # records reversed after a readback mismatch
CAUSES = [8, 11, 10, 16, 13, 12]                       # distinct causes behind them (INC-2027-031's 37 share one cause)

# ---------- employee file for the disclosure worked example (synthetic; FY2027, 1 Jan to 31 Dec 2027) ----------
# Regional totals follow Chapter 34 (Americas 24,600; UK 7,100; continental Europe 2,000; Asia-Pacific 1,800;
# India 1,400; Middle East 1,100); the splits inside a region were set for this edition.
COUNTRIES = {"US": 20600, "CA": 4000, "UK": 7100, "NL": 900, "DE": 1100, "AU": 1600, "SG": 200,
             "IN": 1400, "AE": 700, "SA": 400}
FY_START, FY_END = dt.date(2027, 1, 1), dt.date(2027, 12, 31)
HOURLY_BASE = {"US": 41.0, "CA": 36.0, "UK": 31.0, "NL": 33.0, "DE": 34.0, "AU": 37.0, "SG": 30.0,
               "IN": 9.0, "AE": 28.0, "SA": 27.0}   # synthetic, one reporting currency
SMALL_CELL = 10


def employees(seed=SEED):
    """Synthetic employee file: headcount at year end per COUNTRIES plus the year's leavers."""
    rng = random.Random(seed)
    rows, n = [], 0
    for c, size in COUNTRIES.items():
        field_share = 0.62 if c in ("US", "CA", "AU", "AE", "SA") else 0.45
        leavers = round(size * rng.uniform(0.09, 0.15))
        for k in range(size + leavers):
            n += 1
            field = rng.random() < field_share
            g = rng.choices(["M", "F", "O", "NR"], weights=[0.74, 0.255, 0.002, 0.003] if field else [0.48, 0.51, 0.004, 0.006])[0]
            contract = rng.choices(["permanent", "temporary", "non_guaranteed"], weights=[0.88, 0.09, 0.03])[0]
            if c in ("AE", "SA") and contract == "non_guaranteed":
                contract = "temporary"
            fte = 1.0 if rng.random() < 0.9 else rng.choice([0.5, 0.6, 0.8])
            grade = rng.choices([1, 2, 3, 4, 5], weights=[30, 30, 22, 13, 5])[0]
            # men are over-represented in higher grades in the field workforce (synthetic structure)
            if g == "M" and field and rng.random() < 0.18:
                grade = min(5, grade + 1)
            hourly = HOURLY_BASE[c] * (0.75 + 0.22 * grade) * rng.lognormvariate(0, 0.12)
            annual = hourly * 1950 * fte * (1 + 0.04 * grade) + (rng.random() < 0.2) * hourly * 200
            start = FY_START - dt.timedelta(days=rng.randint(1, 4000)) if k < size or rng.random() < 0.8 \
                else FY_START + dt.timedelta(days=rng.randint(0, 200))
            leave = None; reason = None
            if k >= size:
                leave = max(start, FY_START) + dt.timedelta(days=rng.randint(0, (FY_END - max(start, FY_START)).days))
                reason = rng.choices(["voluntary", "dismissal", "retirement", "death_in_service", "end_of_temporary"],
                                     weights=[70, 12, 9, 0.5, 8.5])[0]
            rows.append({"id": f"E{n:05d}", "country": c, "gender": g, "contract": contract, "fte": fte,
                         "grade": grade, "hourly": round(hourly, 2), "annual": round(annual, 0),
                         "start": start, "leave": leave, "reason": reason})
    top = max(rows, key=lambda r: r["annual"] if r["leave"] is None else 0)
    top["annual"] = 4_100_000.0          # the chief executive's total remuneration (synthetic)
    return rows


# ---------- the generative AI profile crosswalk (NIST AI 600-1, July 2024; quotations tested against the saved text) ----------
CROSSWALK = [
    # action id, quotation (as published, ligatures normalised), Chapter 36 control, evidence, status
    ("MS-2.3-002", "Evaluate claims of model capabilities using empirically validated methods.",
     "Claim-Status Ledger weight on every pack number (Takefen 70% re-run at 24%)", "synthetic test", "mapped"),
    ("MS-2.5-001", "Avoid extrapolating GAI system performance or capabilities from narrow, nonsystematic, and anecdotal assessments.",
     "results page carries only numbers measured in production", "designed", "mapped"),
    ("MS-4.2-002", "Evaluate GAI system performance in real-world scenarios",
     "page 3 promotion test: a production reading replaces a seeded-cohort result", "designed", "partial"),
    ("MS-2.5-003", "Review and verify sources and citations in GAI system outputs",
     "N1: every number in an incident note must appear on the fact sheet", "synthetic test", "mapped"),
    ("GV-2.1-001", "Establish organizational roles, policies, and procedures for communicating GAI incidents and performance to AI Actors and downstream stakeholders (including those potentially impacted)",
     "one fact sheet, four readers, a named signer per note", "synthetic test", "mapped"),
    ("GV-4.3-002", "Establish organizational practices to identify the minimum set of criteria necessary for GAI system incident reporting",
     "incident page fields: id, targets met and missed, owner, cause, way back", "designed", "partial"),
    ("MG-4.3-001", "Conduct after-action assessments for GAI system incidents to verify incident response and recovery processes are followed and effective",
     "runbook targets scored on page 4 (8 of 9 met for INC-2027-031)", "synthetic record", "mapped"),
    ("MG-4.3-002", "Establish and maintain policies and procedures to record and track GAI system reported errors, near-misses, and negative impacts.",
     "readback-mismatch reversals per quarter on a u-chart; near-misses not yet recorded", "synthetic test", "partial"),
    ("MS-4.2-004", "Monitor and document instances where human operators or other systems override the GAI",
     "corrections a signer made to notes that passed every check (4 of 11)", "synthetic record", "mapped"),
    ("MS-1.3-003", "Verify those conducting structured human feedback exercises are not directly involved in system development tasks for the same GAI model.",
     "re-grade requests go to internal audit, not to the team that built the agent", "designed", "partial"),
    ("MG-4.1-005", "Share transparency reports with internal and external stakeholders that detail steps taken to update the GAI system to enhance transparency and accountability.",
     "employee panel receives the redesign canvas summary before the next pack", "designed", "partial"),
    ("GV-1.6-001", "Enumerate organizational GAI systems for incorporation into AI system inventory",
     "named-human count scope line: two systems of five promised", "synthetic record", "gap"),
]
RISKS_600_1 = [
    # risk (as named in NIST AI 600-1 section 2), Chapter 36 reading, assessed?
    ("CBRN Information or Capabilities", "not assessed: internal HR agents with no such content in scope", "not assessed"),
    ("Confabulation", "notes that passed every check still carried false sentences (4 of 11)", "assessed"),
    ("Dangerous, Violent, or Hateful Content", "not assessed for HR notes", "not assessed"),
    ("Data Privacy", "union note must identify no individual; small cells suppressed in packs", "assessed"),
    ("Environmental Impacts", "tokens counted (about 39,000), energy not measured", "partial"),
    ("Harmful Bias or Homogenization", "attrition model 2.18 and 6.50 times over-fifties (Chapter 36 falls)", "assessed"),
    ("Human-AI Configuration", "signer reads every note; automation bias not measured", "partial"),
    ("Information Integrity", "every pack number bound to a record hash", "assessed"),
    ("Information Security", "agent identity with an unowned payroll grant (Straits Ledger)", "partial"),
    ("Intellectual Property", "not assessed", "not assessed"),
    ("Obscene, Degrading, and/or Abusive Content", "not assessed", "not assessed"),
    ("Value Chain and Component Integration", "payroll feed retry outside the agent's readback (INC-2027-031)", "assessed"),
]
