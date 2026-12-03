"""Run the R34 M&A mapping and mobility/succession examples (synthetic)."""
import json
from datetime import date
from jobarch import normalise_jd
from skills import Store, Evidence
import ma_mobility as mm

out = {}
BM = {"BM-PAY-03": "process payroll for employees calculate gross to net pay deductions tax and social insurance reconcile payroll registers resolve pay queries",
      "BM-LOG-03": "coordinate inbound and outbound shipments schedule carriers track deliveries manage warehouse stock and transport documents",
      "BM-CSE-03": "handle escalated customer complaints investigate root causes negotiate resolutions with customers and internal teams de-escalate difficult conversations"}
bm_tok = {k: normalise_jd(v)["tokens"] for k, v in BM.items()}
BM_JOB = {"BM-PAY-03": "KR-104 Payroll Specialist", "BM-LOG-03": "KR-210 Logistics Coordinator", "BM-CSE-03": "KR-103 Customer Escalations Analyst"}
ACQ = [  # Brindle Freight (synthetic acquired company)
 {"id": "BF-01", "title": "Shipment Coordinator", "level": "B3", "grade": "G7", "incumbents": 18,
  "description": "Coordinate inbound and outbound shipments, book and schedule carriers, track deliveries and prepare transport documents."},
 {"id": "BF-02", "title": "Senior Shipment Coordinator", "level": "B3", "grade": "G8", "incumbents": 6,
  "description": "Senior coordinator: schedule carriers for outbound shipments, track deliveries, manage transport documents and warehouse stock issues."},
 {"id": "BF-03", "title": "Payroll Administrator", "level": "B4", "grade": "G8", "incumbents": 3,
  "description": "Process monthly payroll, calculate gross to net pay, tax and social insurance deductions, reconcile payroll registers and resolve queries."},
 {"id": "BF-04", "title": "Customer Care Lead", "level": "BL", "grade": "G9", "incumbents": 2,
  "description": "Lead the customer care desk, handle escalated complaints and coach agents."},
 {"id": "BF-05", "title": "Customs Specialist", "level": "B3", "grade": "G8", "incumbents": 4,
  "description": "Classify goods under tariff codes, prepare customs declarations and liaise with brokers and customs authorities."},
 {"id": "BF-06", "title": "Ops Analyst", "level": "B5", "grade": "G8", "incumbents": 2,
  "description": "Operations analyst supporting service and logistics teams with reports and process improvement."},
]
rows = mm.map_jobs(ACQ, bm_tok, BM_JOB)
out["mapping"] = rows
out["conflicts"] = mm.conflicts(rows, ACQ)
# the analyst resolves BF-02 by hand (recorded reason), which creates a many-to-one merge the panel must see
resolved = [dict(r) for r in rows]
for r in resolved:
    if r["acquired"] == "BF-02":
        r.update(status="PROPOSED", proposed_job="KR-210 Logistics Coordinator", proposed_level="P3",
                 reasons=["analyst: 'senior' is a tenure title at Brindle, not a level; same work as BF-01"])
out["conflicts_after_analyst"] = mm.conflicts(resolved, ACQ)
out["pay_after_analyst"] = mm.pay_check(resolved, {"BF-01": [31000, 32500, 33800, 35200] + [33000] * 14, "BF-02": [38900, 39500, 41200, 40100, 39800, 42600],
       "BF-03": [43800, 45100, 47900]}, {"P3": (30500, 40500), "P4": (36000, 47000)})
PAY = {"BF-01": [31000, 32500, 33800, 35200] + [33000] * 14, "BF-02": [38900, 39500, 41200, 40100, 39800, 42600],
       "BF-03": [43800, 45100, 47900], "BF-04": [48000, 49500], "BF-05": [40000] * 4, "BF-06": [41000, 42000]}
RANGES = {"P3": (30500, 40500), "P4": (36000, 47000), "M2": (44000, 58000)}
out["pay"] = mm.pay_check(rows, PAY, RANGES)
OURS = {"log.carrier_scheduling": {"label": "Carrier scheduling", "esco_uri": None},
        "pay.gross_to_net": {"label": "calculate wages (gross to net)", "esco_uri": "http://data.europa.eu/esco/skill/demo-gross-to-net"},
        "trade.customs_docs": {"label": "Customs documentation", "esco_uri": None}}
ACQ_SK = [{"label": "Gross-to-net payroll", "esco_uri": "http://data.europa.eu/esco/skill/demo-gross-to-net"},
          {"label": "carrier scheduling", "esco_uri": None}, {"label": "Tariff classification", "esco_uri": None},
          {"label": "Dangerous goods (ADR) awareness", "esco_uri": None}]
out["skills_map"] = mm.map_skills(ACQ_SK, OURS)
# mobility and succession
T = date(2027, 11, 1)
st = Store({"wms.config": {"label": "warehouse management system configuration", "pace": "fast", "esco_uri": None},
            "plan.inventory": {"label": "inventory planning", "pace": "stable", "esco_uri": None},
            "lead.people": {"label": "leading a team", "pace": "stable", "esco_uri": None},
            "data.sql": {"label": "SQL", "pace": "fast", "esco_uri": None},
            "hs.iosh": {"label": "health and safety certificate (synthetic)", "pace": "fast", "esco_uri": None}})
E = lambda p, s, l, src, ref, d, vu=None: st.add(Evidence(p, s, l, src, ref, d, valid_until=vu, by="sys"), "sys")
for p, rows_ in {
    "E1": [("wms.config", 3, "assessment", "wms-assess-2027", date(2027, 3, 1)), ("plan.inventory", 3, "manager_confirmed", "rev-2027", date(2027, 6, 1)),
           ("lead.people", 2, "manager_confirmed", "rev-2027", date(2027, 6, 1)), ("data.sql", 3, "assessment", "sql-2026", date(2026, 9, 1)),
           ("hs.iosh", 3, "certification", "iosh-2026", date(2026, 5, 1), date(2029, 5, 1))],
    "E2": [("wms.config", 3, "self_declared", "profile", date(2027, 9, 1)), ("plan.inventory", 3, "assessment", "plan-2027", date(2027, 2, 1)),
           ("lead.people", 3, "manager_confirmed", "rev-2027", date(2027, 6, 1)), ("data.sql", 2, "self_declared", "profile", date(2027, 9, 1)),
           ("hs.iosh", 3, "certification", "iosh-2024", date(2024, 4, 1), date(2027, 4, 1))],
    "E3": [("wms.config", 3, "assessment", "wms-2027", date(2027, 1, 10)), ("plan.inventory", 4, "assessment", "plan-2027", date(2027, 2, 1)),
           ("lead.people", 3, "manager_confirmed", "rev-2027", date(2027, 6, 1)), ("data.sql", 3, "assessment", "sql-2027", date(2027, 5, 1)),
           ("hs.iosh", 3, "certification", "iosh-2027", date(2027, 1, 1), date(2030, 1, 1))],
    "E4": [("wms.config", 2, "manager_confirmed", "rev-2024", date(2024, 6, 1)), ("plan.inventory", 2, "self_declared", "profile", date(2027, 8, 1)),
           ("lead.people", 1, "self_declared", "profile", date(2027, 8, 1))],
    "E5": [("wms.config", 4, "assessment", "wms-2027", date(2027, 4, 1)), ("plan.inventory", 3, "manager_confirmed", "rev-2027", date(2027, 6, 1)),
           ("lead.people", 3, "manager_confirmed", "rev-2027", date(2027, 6, 1)), ("data.sql", 3, "assessment", "sql-2027", date(2027, 4, 1)),
           ("hs.iosh", 3, "certification", "iosh-2026", date(2026, 2, 1), date(2029, 2, 1))],
}.items():
    for r in rows_:
        E(p, *r)
st.evidence.append(Evidence("E4", "data.sql", 3, "inferred", "course: SQL basics", date(2027, 10, 1), status="proposed", by="inference-service"))
REQ = {"wms.config": 3, "plan.inventory": 3, "lead.people": 3, "data.sql": 2, "hs.iosh": 3}
OPEN = {"E1": True, "E2": True, "E3": False, "E4": True, "E5": True}     # E3 has not opted in
sl = mm.mobility_shortlist(st, list(OPEN), REQ, OPEN, T)
out["shortlist"] = sl
out["slate"] = mm.succession_slate(sl)
out["my_matches_E4"] = mm.my_matches(st, "E4", {"Site Planning Lead": REQ, "Inventory Planner": {"plan.inventory": 2, "wms.config": 2}}, T)
out["nco"] = {k: {"candidates": v["candidates"], "checks": mm.check_nco(v, {"payroll clerk": "4313", "software developer": "2512",
                                                                              "compensation and benefits specialist": "2423"}[k])} for k, v in mm.NCO2015.items()}
json.dump(out, open("ma_mobility_output.json", "w"), indent=1, default=str, ensure_ascii=False)
lines = []
for r in out["mapping"]:
    lines.append(f"{r['acquired']} {r['title']:<28} n={r['incumbents']:>2} {r['status']:<13} -> {r['proposed_job']} {r['proposed_level']} top={r['top3'][0]} {'; '.join(r['reasons'])}")
lines.append(f"conflicts: {out['conflicts']}")
lines.append(f"pay flags: {out['pay']}")
lines.append(f"after analyst resolves BF-02: conflicts={out['conflicts_after_analyst']} pay flags={out['pay_after_analyst']}")
for s in out["skills_map"]:
    lines.append(f"skill: {s['acquired']:<32} -> {s['ours']} [{s['status']}, {s['basis']}]")
for r in sl:
    lines.append(f"{r['person']}: {r['readiness']:<38} gaps={r['gaps']} refresh={r['refresh']}")
lines.append(f"slate: {out['slate']}")
lines.append(f"E4 own view: {out['my_matches_E4']}")
for k, v in out["nco"].items():
    lines.append(f"NCO {k}: {[c for c, _ in v['candidates']]} checks={v['checks']}")
open("ma_mobility_output.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
