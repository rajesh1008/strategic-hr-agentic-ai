"""Synthetic fixtures for the Chapter 35 additions (Hartwell only; seed 20261201; no model is called).

Every number marked 'assumption' is a planning input chosen for this chapter, not a measurement.
"""
import os, sys
T34 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ch34_operating_model_economics")
if T34 not in sys.path:
    sys.path.insert(0, T34)

SEED = 20261201

# ---------- release pipeline (ka.manager release 2028.04, synthetic) ----------
ENVS = [
    dict(name="dev",     data="synthetic", secrets="kv-dev",     can_reach=["dev"],              output_to="engineers"),
    dict(name="staging", data="masked",    secrets="kv-staging", can_reach=["staging"],          output_to="engineers"),
    dict(name="shadow",  data="live",      secrets="kv-shadow",  can_reach=["shadow", "prod-read"], output_to="reviewers"),
    dict(name="prod",    data="live",      secrets="kv-prod",    can_reach=["prod", "prod-read"], output_to="users"),
]
MANIFEST = {
    "service": "ka.manager", "release": "2028.04",
    "model_id": "pinned-model-2028-03",        # read-only: the pipeline reads it and never changes it
    "prompt_sha": "5d1f0c2", "golden_set": "K01-K20+B01-B12 v3",
    "tools": {"search_policy": "2.1", "get_pay_band": "1.2"},
    "entitlement_matrix": "M v15",
    "flags": {"band_tool_enabled": {"US": True, "UK": True, "DE": False, "NL": False}},
}
OWNERS = {"ka.manager": "Megan Hale"}
AGENT_IDENTITIES = {"svc-ka-manager", "svc-askhartwell"}
BUILDERS = {"hyd-build-ka"}

# Canary for release 2028.04 (assumptions)
CANARY = dict(p0=0.01, p1=0.04, alpha=0.05, beta=0.10,
              daily_questions=900,          # assumption: ka.manager questions a working day, US and UK
              stages=(0.05, 0.25, 0.50, 1.0),
              graded_per_day=40)            # assumption: independent gradings a day (Tom Reilly's team)

# ---------- resilience (services from the Hand-Over Board; harm clocks are assumptions) ----------
SERVICES = {
    #  id: name, harm clock (MTD, hours), manual fallback duration (hours), trail export interval (hours), RPO need (hours)
    "S1": dict(name="Northgate platform and scheduler", mtd=72, manual=24, export_every=24, rpo=24, vendor="Northgate"),
    "S2": dict(name="hire path configuration",          mtd=72, manual=16, export_every=24, rpo=24, vendor=None),
    "S3": dict(name="HW4 decision-export adapter",      mtd=48, manual=8,  export_every=1,  rpo=4,  vendor=None),
    "S4": dict(name="AskHartwell controlled actions",   mtd=8,  manual=1,  export_every=24, rpo=4,  vendor="model endpoint"),
    "S5": dict(name="knowledge assistant (ka.manager)", mtd=24, manual=1,  export_every=24, rpo=24, vendor="model endpoint"),
    "S6": dict(name="payroll readback",                 mtd=24, manual=10, export_every=6,  rpo=6,  vendor=None),
}
DEPENDS = {   # monthly availability of each component (assumptions, not measured)
    "S4": {"model endpoint": 0.995, "Hartwell Gate": 0.999, "HartwellOne": 0.998, "agent runtime": 0.998},
}
MANUAL_AVAIL = 0.97          # assumption: chance the manual route is staffed and working when called
OUTAGE = dict(rate=6.0, median_min=45.0, sigma=1.2)   # assumption: model endpoint outages
AHT_CONTAINED_MIN = 8.0      # assumption: minutes a person takes on an enquiry the agent would have closed
RESERVE_ADVISERS = 6         # assumption: cross-trained advisers who can be called within an hour

# Supplier contingency test for S1 (synthetic; held 23 May 2028)
CONTINGENCY_TEST = dict(service="S1", date="2028-05-23", target_switch_h=4.0, switch_h=3.2,
                        export_restored=True, export_rows_checked=500, export_rows_matched=500,
                        candidates_paused_messages=True, recruiters_scheduled_by_hand=37,
                        employees_told=True, decisions_made_during_test=0)

# ---------- decommissioning: legacy applicant-tracking screening rules (retired at the 1 October 2027 cutover) ----------
RETIRED = dict(service="legacy ATS knock-out rules", retired="2027-10-01", eu_high_risk=True,
               last_decision="2027-09-30", policy_years=3,          # assumption: retention set by counsel
               open_appeals_close="2028-02-14", legal_hold_end=None,
               done={"DC-1": True, "DC-2": True, "DC-3": True, "DC-4": False, "DC-5": True,
                     "DC-6": False, "DC-7": True, "DC-8": True, "DC-9": False})

# ---------- appeals: reconsideration requests on the hire path, Q1 2028 (synthetic) ----------
APPEALS = {   # region: decisions, requests, upheld
    "US": (5200, 104, 9), "UK": (1450, 41, 3), "NL": (180, 9, 3), "CA": (760, 15, 1),
}
AUDIT = dict(sampled=200, errors=6)       # independent audit of decisions, same quarter (synthetic)

# ---------- pilot for DR-34-02 (assumptions) ----------
PILOT = dict(regions=("UK", "NL"), weeks=8, design_effect_icc=0.05, contacts_per_person_in_window=1.2,
             aht_cv=0.8, history_pairs=61, seeded_pairs=40)

# ---------- promotion records (synthetic) ----------
def promotion_records(digest_ok: str, digest_other: str) -> dict:
    """2028.03 is the wording release Chapter 34 describes; 2028.04 is the next one."""
    base = [dict(env="staging", digest=digest_ok, passed=True), dict(env="shadow", digest=digest_ok, passed=True)]
    return {
        "2028.03": base + [dict(env="prod", digest=digest_other, passed=True, approver="hyd-release-lead",
                                submitter="hyd-release-lead", dispatcher="hyd-build-ka",
                                dispatcher_separately_authenticated=False, model_id="pinned-model-2028-03")],
        "2028.04": base + [dict(env="prod", digest=digest_ok, passed=True, approver="Megan Hale",
                                submitter="Ananya Rao", dispatcher="gate-dispatch",
                                dispatcher_separately_authenticated=True, model_id="pinned-model-2028-03")],
    }

OBSERVED_PROD = {   # what was running on 2 May 2028 (synthetic): one flag differs from the manifest
    **{k: v for k, v in MANIFEST.items() if k != "flags"},
    "flags": {"band_tool_enabled": {"US": True, "UK": True, "DE": True, "NL": False}},
}

# ---------- monitoring plan (MANAGE 4.1 elements), six services, July 2028 (synthetic) ----------
_full = dict(metric=1, threshold=1, owner=1, every=1, source=1, action=1, user_input=1,
             appeal_override=1, incident_link=1, change_trigger=1, retire_trigger=1)
PLAN = {
    "S1": {**_full, "retire_trigger": 0},
    "S2": {**_full},
    "S3": {**_full, "user_input": 0, "appeal_override": 0},
    "S4": {**_full, "retire_trigger": 0},
    "S5": {**_full, "appeal_override": 0, "retire_trigger": 0},
    "S6": {**_full, "user_input": 0},
}

# ---------- notice to the people whose pay bands reached a draft in shadow (September 2027, synthetic) ----------
NOTICE_DRAFT = (   # the first draft, written from the incident log
    "[What happened] Due to a defect in the LLM tool layer, compensation band data for {n} employees was exposed "
    "to the model during shadow inference between 30 August and 2 September 2027 and surfaced in a draft response. "
    "[What we have done] Remediated. [Who to contact] TBC."
)
NOTICE_FACTS = {"date": "2 September 2027", "people": "three", "contact": "Marta Kowalski"}
NOTICE = (
    "[What happened] On 2 September 2027 a new feature of the managers' assistant was being tested. "
    "It put your pay band into a draft answer about you. "
    "[Which of your information] Only your pay band was included. No salary, review or personal details were. "
    "[When] The drafts were made between 30 August and 2 September 2027. "
    "[What we have done] The draft went to one HR partner, not to a manager. We switched the feature off on 2 September. "
    "We have changed it so it checks who may see a band before it looks one up. "
    "[What it means for you] Our check found three people affected, and no manager saw your band. "
    "You do not need to do anything. "
    "[What you can do] You can ask us for the record of what was shown and to whom. "
    "[Who to contact] Contact Marta Kowalski, privacy lead, or your HR partner. "
    "[How to complain] You can raise a grievance, or complain to the data protection authority where you work."
)
