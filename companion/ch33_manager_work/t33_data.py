"""Synthetic Hartwell fixtures for Chapter 33's added sections (SEED 20261201).

Every number here is an ASSUMPTION for a synthetic company, labelled as such.
Figures that repeat the chapter (212 supervisors, 45-hour week, about 70
proposals a week, 15% flagged, canvas shares, 2.7 budgeted approval hours)
are taken from the chapter's own synthetic fixtures; the rest are new
assumptions recorded here, not measurements.
"""
SEED = 20261201

# Hartwell US field supervisors (FS-US), canvas FS-US v1 (chapter fixtures)
FS_US = {
    "supervisors": 212, "week_hours": 45.0, "reports": 14,        # reports: NEW assumption (two crews of seven)
    "proposals_per_report": 5.0,                                   # 70 a week at 14 reports
    "p_flag": 0.15,
    "flag_minutes_median": 10.0, "flag_minutes_sigma": 0.5,       # lognormal; mean 11.33 min (NEW assumption)
    "clean_seconds": 8.0,                                          # NEW assumption
    "per_report_hours": 0.90,                                      # one-to-ones, rota, coaching current crew (NEW)
    "handoff_hours_per_report": 0.9 / 14,                          # 2% of 45 h at 14 reports
    "check_hours": 0.017 * 45,                                     # weekly sample with HR operations (1.7%)
    "coaching_new_hours": 0.018 * 45,                              # first-year technicians (1.8%)
    "approval_budget_hours": 0.06 * 45,                            # 2.7 h in the canvas
}
# the non-agent week at 14 reports is 88.5% of 45 h; the fixed part is what is left after per-report work
FS_US["fixed_hours"] = round(45.0 * (1 - 0.08 - 0.017 - 0.018) - FS_US["reports"] * FS_US["per_report_hours"], 3)

REGIONS = {"CO": 9, "TX": 9, "IL": 6}                              # depots per state (NEW; 24 depots)
ABSENCE = 0.12                                                     # share of working days a holder is away (NEW)

# Human-agent team designs for the leave / shift / overtime proposal flow
STEPS_V2 = [
    # id, actor, consequential, writes, role, minutes per item, items per week per supervisor
    {"id": "S1", "what": "take request, draft proposal", "actor": "agent", "consequential": False, "writes": False, "role": "agent:askhartwell"},
    {"id": "S2", "what": "run site checks", "actor": "code", "consequential": False, "writes": False, "role": "code:site_checks"},
    {"id": "S3", "what": "write card from check results", "actor": "agent", "consequential": False, "writes": False, "role": "agent:askhartwell"},
    {"id": "S4", "what": "decide proposal", "actor": "human", "consequential": True, "writes": False, "role": "field_supervisor"},
    {"id": "S5", "what": "re-run checks at approval", "actor": "code", "consequential": False, "writes": False, "role": "code:site_checks"},
    {"id": "S6", "what": "write to rota and payroll", "actor": "dispatcher", "consequential": True, "writes": True, "role": "dispatcher:signed", "after": "S4"},
    {"id": "S7", "what": "weekly sample of approvals and reasons", "actor": "human", "consequential": False, "writes": False, "role": "hr_operations"},
    {"id": "S8", "what": "employee challenge", "actor": "human", "consequential": True, "writes": False, "role": "hr_operations"},
    {"id": "S9", "what": "stop the agent", "actor": "human", "consequential": True, "writes": False, "role": "hr_shared_services_lead", "stop": True},
]
