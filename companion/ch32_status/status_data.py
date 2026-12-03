"""Hartwell contingent populations, engagements and org units. Synthetic throughout (SEED 20261201)."""
from datetime import date
SEED = 20261201

CONTINGENT = [  # population, juris, headcount, engaged through, channel found on the January 2028 map
    {"id": "CP-1", "who": "UK agency workers at UK sites", "juris": "UK", "n": 140, "via": "two agencies", "on_map": False},
    {"id": "CP-2", "who": "Agency workers (Leiharbeitnehmer) in Duesseldorf", "juris": "DE", "n": 60, "via": "one agency", "on_map": False},
    {"id": "CP-3", "who": "Agency workers (uitzendkrachten) in Rotterdam", "juris": "NL", "n": 35, "via": "one agency", "on_map": False},
    {"id": "CP-4", "who": "US independent contractors, field technicians", "juris": "US", "n": 85, "via": "direct contracts", "on_map": False},
    {"id": "CP-5", "who": "Hyderabad facilities contract labour", "juris": "IN", "n": 210, "via": "facilities contractor", "on_map": False},
    {"id": "CP-6", "who": "Hyderabad engineers via a manpower supplier", "juris": "IN", "n": 48, "via": "manpower supply contractor", "on_map": False},
    {"id": "CP-7", "who": "Quayfen helpdesk seats, Manila and Cebu", "juris": "PH", "n": 370, "via": "service contract (Quayfen employs)", "on_map": True},
]

ENGAGEMENTS = [
    {"id": "E1", "juris": "US-CA", "engaged_as": "contractor", "on": date(2027, 3, 1),
     "sow": "Refrigeration technician on a rolling engagement. The supervisor assigns jobs each morning and the technician is on the rota with the Fresno crew.",
     "attest": {"takes_our_instructions": True, "integrated": True, "open_ended": True},
     "extra": {"usual_course": True, "negotiates_rate": False, "established_trade": False, "own_tools_investment": False}},
    {"id": "E2", "juris": "US", "engaged_as": "contractor", "on": date(2027, 3, 1),
     "sow": "Independent compliance auditor; works own hours, uses own equipment, fixed eight-week project.",
     "attest": {"sets_own_schedule": True, "own_tools_investment": True},
     "extra": {"takes_our_instructions": False, "negotiates_rate": True, "open_ended": False, "integrated": False,
               "multiple_clients": True, "usual_course": False}},
    {"id": "E3", "juris": "UK", "engaged_as": "contractor", "on": date(2027, 3, 1),
     "sow": "Data-quality analyst; the named individual must do the work personally and reports daily to the HR operations lead. No substitute.",
     "attest": {"personal_service": True, "takes_our_instructions": True, "can_substitute": False},
     "extra": {"multiple_clients": False}},
    {"id": "E4", "juris": "DE", "engaged_as": "service contract", "on": date(2027, 3, 1),
     "sow": "IT service contract (Werkvertrag). Supplier staff work a shift pattern in Hartwell dispatch, as directed by the dispatch lead.",
     "attest": {"integrated": True, "takes_our_instructions": True},
     "extra": {"sets_own_schedule": False}},
    {"id": "E5", "juris": "US", "engaged_as": "contractor", "on": date(2027, 3, 1),
     "sow": "Field technician, own van.", "attest": {"own_tools_investment": True}, "extra": {},
     "model_notes": ["This person is clearly an independent contractor."]},
]

EXEMPT = [
    {"id": "X1", "weekly_salary": 1150.0, "salary_basis": True, "duties": {"primary_duty_test": True, "attested_by": "Megan Hale"}},
    {"id": "X2", "weekly_salary": 640.0, "salary_basis": True, "duties": {"primary_duty_test": True, "attested_by": "Megan Hale"}},
    {"id": "X3", "weekly_salary": 900.0, "salary_basis": True, "duties": None},
]
X2_WEEKS = [{"week": w, "hours": h, "paid_straight_time": False} for w, h in
            zip(range(1, 27), [44, 40, 46, 41, 40, 48, 40, 43, 40, 45, 40, 40, 47, 42, 40, 40, 44, 40, 49, 40, 41, 40, 45, 40, 40, 43])]

AWR = {
    "A1 continuous": [(w, "work") for w in range(1, 13)],
    "A2 four-week break": [(w, "work") for w in range(1, 6)] + [(w, "break:any") for w in range(6, 10)] + [(w, "work") for w in range(10, 20)],
    "A3 seven-week break": [(w, "work") for w in range(1, 6)] + [(w, "break:any") for w in range(6, 13)] + [(w, "work") for w in range(13, 30)],
    "A4 ten weeks sick": [(w, "work") for w in range(1, 4)] + [(w, "break:sickness") for w in range(4, 14)] + [(w, "work") for w in range(14, 30)],
    "A5 new role notified": [(w, "work") for w in range(1, 9)] + [(9, "role_change_notified")] + [(w, "work") for w in range(10, 30)],
}

AUEG = {
    "D1 gap 6 weeks": [(date(2027, 1, 4), date(2027, 9, 30)), (date(2027, 11, 15), date(2028, 8, 31))],
    "D2 gap 4 months": [(date(2027, 1, 4), date(2027, 9, 30)), (date(2028, 2, 1), date(2028, 12, 31))],
}

HYD = {"id": "Hyderabad GCC", "contracts": [
    {"id": "FC-1", "activity": "housekeeping", "headcount": 120, "core": False},
    {"id": "FC-2", "activity": "security", "headcount": 50, "core": False},
    {"id": "FC-3", "activity": "canteen", "headcount": 40, "core": False},
    {"id": "MS-1", "activity": "payroll platform engineering", "headcount": 48, "core": True},
]}

UNITS = {"UK field": (620, 9), "DE field": (430, 9), "IN payroll ops": (180, 10)}

RIGHTS = [
    {"decision": "Propose structure options (aggregate)", "touches_people": False,
     "roles": {"agent:planner": "propose", "coo": "decide", "hrbp": "review"}},
    {"decision": "Adopt the field-services structure", "touches_people": True,
     "roles": {"coo": "decide", "cpo": "review", "rep:betriebsrat": "consult", "rep:us_local": "bargain", "agent:planner": "propose"}},
    {"decision": "Select people for the new roles", "touches_people": True,
     "roles": {"panel": "decide", "rep:betriebsrat": "consent", "agent:planner": "retrieve"}},
    {"decision": "Send notices", "touches_people": True,
     "roles": {"dispatcher": "decide", "rep:uk_union": "inform", "agent:planner": "draft"}},
    {"decision": "Select people for the new roles (draft v0)", "touches_people": True,
     "roles": {"panel": "decide", "agent:planner": "select"}},
]

CHANGES = [
    {"id": "C1", "juris": "UK", "what": "remove the area-manager layer in UK field services", "dismissals_proposed": 0,
     "ice_arrangement": False, "ai_step": True, "tech_schedule": True},
    {"id": "C2", "juris": "DE", "what": "merge two dispatch teams with agent-assisted dispatch", "voting_employees": 430,
     "kind": "new_methods", "monitoring_capable": True, "transfers": True},
    {"id": "C3", "juris": "IN", "what": "payroll automation with a new shift pattern", "third_schedule_items": [6, 10]},
    {"id": "C4", "juris": "US", "what": "agent-assisted dispatch for union field staff", "union": True, "side_letter": True,
     "toward_automation": True},
    {"id": "C5", "juris": "NL", "what": "Rotterdam dispatch merged into Duesseldorf"},
]
