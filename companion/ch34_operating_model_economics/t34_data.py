"""Hartwell planning fixtures for the operating-model economics sections (synthetic).

Every number here is an assumption for a synthetic company. Headcounts by region and the
unit costs marked 'Ch2' repeat figures printed earlier in the book; everything else was set
for these sections and is labelled as an assumption in the text. Nothing here is measured.
"""
SEED = 20261201
FTE_HOURS = 1720                      # hours per FTE-year (Ch2)

# Regions used by the comparison. Headcounts repeat earlier chapters:
# US 20,600 + Canada 4,000; UK 7,100 (31,700 less US and Canada); NL 900 + DE 1,100;
# Australia 1,600 + Singapore hub 200; Hyderabad 1,400; UAE 500 + Saudi Arabia 600.
REGIONS = {
    #  name        staff   utc_offset  hr_staff  eligible  lang_law_share  loaded_cost_usd
    "AMER": dict(staff=24600, utc=-7.0, hr=190, eligible=19, spec=0.10, cost=116680),
    "UK":   dict(staff=7100,  utc=0.0,  hr=70,  eligible=7,  spec=0.25, cost=98000),
    "CEU":  dict(staff=2000,  utc=1.0,  hr=30,  eligible=3,  spec=0.60, cost=104000),
    "APAC": dict(staff=1800,  utc=10.0, hr=24,  eligible=2,  spec=0.20, cost=101000),
    "IND":  dict(staff=1400,  utc=5.5,  hr=16,  eligible=2,  spec=0.30, cost=34710),
    "ME":   dict(staff=1100,  utc=4.0,  hr=10,  eligible=1,  spec=0.50, cost=88000),
}
assert sum(r["staff"] for r in REGIONS.values()) == 38000
assert sum(r["hr"] for r in REGIONS.values()) == 340      # Ch2: 340 HR people (excludes Hyderabad's 260 HR operations staff)

HYD_COST = 34710          # Ch2: Hyderabad loaded annual cost per adviser, overhead included
DENVER_COST = 116680      # Ch2: Denver loaded annual cost per adviser
NIGHT_PREMIUM = 0.15      # assumption: Hyderabad hours outside 07:00-21:00 IST cost 15% more

# Human route: hand-offs from the service agent to a person.
CONTACTS_PER_EMPLOYEE = 4.0   # assumption: HR contacts per employee per year
CONTAINMENT = 0.40            # assumption for staffing; the vendor's 60% is Claimed (Ch2)
WORK_DAYS = 250
LOCAL_OPEN = (8, 18)          # each region's working day, local time
AHT_GEN_MIN = 18.0            # assumption: minutes a generalist hand-off takes
AHT_SPEC_MIN = 30.0           # assumption: minutes a language-or-law specialist hand-off takes
CENTRAL_SPEC_FACTOR = 1.4     # assumption: a central adviser takes 40% longer on a specialist case
TARGET_WAIT_MIN = 20.0        # service standard: 80% of hand-offs reach a person within 20 minutes
TARGET_SL = 0.80
SHRINKAGE = 0.30              # leave, training, breaks (assumption)

# Agents: the 11 on the ownership register, with highest mode (Line label) and where used.
ALL = tuple(REGIONS)
AGENTS = {
    "svc.ask":          dict(mode="recommend", used=ALL),
    "svc.tickets":      dict(mode="recommend", used=("AMER", "UK", "IND")),
    "svc.sort":         dict(mode="recommend", used=("AMER", "UK")),
    "ka":               dict(mode="retrieve",  used=ALL),
    "pay.desk":         dict(mode="act_with_approval", used=("AMER",)),
    "hire.screen":      dict(mode="recommend", used=("AMER",)),
    "hire.schedule":    dict(mode="act_with_approval", used=("AMER", "UK")),
    "skills.suggest":   dict(mode="recommend", used=ALL),
    "er.casefile":      dict(mode="retrieve",  used=("AMER", "UK", "CEU")),
    "line.reader":      dict(mode="recommend", used=ALL),
    "people.analytics": dict(mode="retrieve",  used=("AMER", "UK", "CEU", "APAC")),
}
assert len(AGENTS) == 11

# Oversight rates (hours a month), consistent with the chapter's 166 funded ownership hours
OWN_H = {"retrieve": 9.0, "recommend": 16.0, "act_with_approval": 22.0}   # per agent variant
EVAL_H = 8.0                                     # per evaluation rerun
EVAL_EVERY = {"retrieve": 3, "recommend": 1, "act_with_approval": 1}      # months between reruns
FORUM_H = 14.0                                   # hours a month for one forum (members' time)
LIAISON_H = 3.0                                  # regional process-owner review per local variant, hybrid
OVERSIGHT_COST_PER_H = 78.0                      # assumption: blended loaded cost of an oversight hour, USD

# Change propagation (working days, exponential means; assumptions)
CHANGES_PER_YEAR = 24            # releases that change what users read or what an agent may do
MU_CENTRAL = 5.0                 # central release lag
MU_REGIONAL = 8.0                # a regional team applying a change itself
MU_LOCAL_REVIEW = 3.0            # a regional process owner reviewing a central change
LOCAL_SHARE = 0.35               # share of (change, region) pairs that touch a local Keep step or law
P_MISS = {"centralised": 0.08, "federated": 0.02, "hybrid": 0.025}   # local-law miss per affected pair

MODELS = ("centralised", "federated", "hybrid")
