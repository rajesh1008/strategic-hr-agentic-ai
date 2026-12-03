"""Hartwell back-office fixture for the R35 workforce-planning additions (synthetic).

Extends the Chapter 31 case: 135 roles in Manchester, Leeds, Glasgow and Rotterdam.
Every number here is synthetic. Absorption readings are the chapter's printed plan,
base and high readings (net of 15% review hours); statuses follow Chapter 4's ledger.
"""
SEED = 20261201
QUARTERS = ["2028Q3", "2028Q4", "2029Q1", "2029Q2", "2029Q3", "2029Q4"]
RAMP = [1 / 3, 2 / 3, 1, 1, 1, 1]          # absorption ramps over the first three quarters

# (site, role) -> roles today (Chapter 31, "Where the restructure started")
ROLE_UNITS = {"hr_admin": 19, "payroll_admin": 14, "site_admin": 102}   # pooled over sites
UNITS = {
    ("Manchester", "hr_admin"): 14, ("Manchester", "payroll_admin"): 10, ("Manchester", "site_admin"): 38,
    ("Leeds", "site_admin"): 26, ("Glasgow", "site_admin"): 17,
    ("Rotterdam", "hr_admin"): 5, ("Rotterdam", "payroll_admin"): 4, ("Rotterdam", "site_admin"): 21,
}
ROLES = ["hr_admin", "payroll_admin", "site_admin"]

# Share of all hours absorbed, net of review (Chapter 31 task-exposure table)
READINGS = {
    "base": {"hr_admin": 0.164, "payroll_admin": 0.068, "site_admin": 0.000},
    "plan": {"hr_admin": 0.225, "payroll_admin": 0.125, "site_admin": 0.088},
    "high": {"hr_admin": 0.258, "payroll_admin": 0.183, "site_admin": 0.136},
}

# Per-task rates behind the readings, for the Monte Carlo: (share, rate, status)
TASKS = {
    "site_admin": [(0.25, 0.32, "Shadow"), (0.20, 0.25, "Tested"), (0.15, 0.20, "Tested")],
}
REVIEW = 0.15
WEIGHTS = {"Claimed": 0.0, "Tested": 0.5, "Shadow": 0.8, "Production": 1.0}

# Historical quarterly flows 2026Q1-2027Q4, pooled over the four sites (synthetic).
# states: hr_admin, payroll_admin, site_admin, platform_ops; exits: left, moved (other Hartwell job)
STATES = ["hr_admin", "payroll_admin", "site_admin", "platform_ops"]
EXITS = ["left", "moved"]
FLOWS = {   # from -> {to: count over 8 quarters}; stays included
    "hr_admin":      {"hr_admin": 149, "payroll_admin": 1, "site_admin": 0, "platform_ops": 1, "left": 6, "moved": 3},
    "payroll_admin": {"hr_admin": 1, "payroll_admin": 103, "site_admin": 0, "platform_ops": 1, "left": 5, "moved": 2},
    "site_admin":    {"hr_admin": 2, "payroll_admin": 0, "site_admin": 779, "platform_ops": 2, "left": 20, "moved": 13},
    "platform_ops":  {"hr_admin": 0, "payroll_admin": 0, "site_admin": 0, "platform_ops": 22, "left": 1, "moved": 1},
}

# Quarterly volumes (driver) and productive hours, for the capacity view (synthetic)
DRIVERS = {  # role: (driver name, volume per quarter today, hours per unit)
    "hr_admin": ("HR service cases", 6_060, 0.98),
    "payroll_admin": ("payroll items", 29_480, 0.15),
    "site_admin": ("work orders and permits", 43_940, 0.73),
}
HOURS_PER_FTE_Q = 1_650 / 4    # contracted hours a quarter
SHRINKAGE = 0.20               # leave, training, meetings

# Headcount bridge sources at 2028-06-30 (synthetic), one row per person-like record key
# HRIS heads/FTE, finance budget positions, payroll payees
BRIDGE = {
    "hris_heads": 135, "hris_fte": 128.6, "budget_positions": 138, "payroll_payees": 137,
    "explained": {
        "budget: approved vacancies not yet filled": 3,
        "payroll: leavers paid final salary in July run": 2,
        "fte: part-time contracts (14 people at 0.6 FTE average)": 5.6,
        "fte: one secondment out, paid by the receiving entity": 0.8,
    },
}

# Skills (from Chapter 27's graph; recorded evidence only) -- share of role holders at level 3+
SKILLS = ["agent_operations", "workflow_configuration", "data_quality", "nl_payroll_rules"]
SKILL_SUPPLY = {   # role -> share of holders with recorded level >= 3
    "hr_admin":      {"agent_operations": 0.10, "workflow_configuration": 0.20, "data_quality": 0.35, "nl_payroll_rules": 0.00},
    "payroll_admin": {"agent_operations": 0.05, "workflow_configuration": 0.10, "data_quality": 0.45, "nl_payroll_rules": 0.25},
    "site_admin":    {"agent_operations": 0.02, "workflow_configuration": 0.05, "data_quality": 0.15, "nl_payroll_rules": 0.00},
    "platform_ops":  {"agent_operations": 0.90, "workflow_configuration": 0.70, "data_quality": 0.60, "nl_payroll_rules": 0.00},
}
# Demand: people needed with each skill at level 3+, by end of each quarter (plan case, synthetic)
SKILL_DEMAND = {
    "agent_operations":       [4, 6, 8, 9, 9, 9],
    "workflow_configuration": [5, 6, 7, 7, 8, 8],
    "data_quality":           [30, 30, 29, 28, 28, 27],
    "nl_payroll_rules":       [2, 2, 2, 2, 2, 2],
}
