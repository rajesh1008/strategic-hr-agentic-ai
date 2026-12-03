"""Worked case extending D08 (synthetic except the D08 panel points, which are quoted from the primary chapter)."""
import json
from datetime import date
from jobarch import *
from skills import *
out = {}
# D08 Table 8.5 factor points (panel scoring agreed with the works council), new scheme; old totals as published
NEW = {"Payroll Specialist": {"skills": 150, "effort": 78, "responsibility": 126, "working_conditions": 58},
       "Logistics Coordinator": {"skills": 140, "effort": 74, "responsibility": 128, "working_conditions": 67},
       "Customer Escalations Analyst": {"skills": 138, "effort": 88, "responsibility": 120, "working_conditions": 59}}
OLD_TOTAL = {"Payroll Specialist": 404, "Logistics Coordinator": 401, "Customer Escalations Analyst": 361}
new_tot = {k: total(v) for k, v in NEW.items()}
rows = compare_schemes(OLD_TOTAL, new_tot, {"Customer Escalations Analyst": 2 / 3})
pairs = [(a, b, equal_value(new_tot[a], new_tot[b]), equal_value(OLD_TOTAL[a], OLD_TOTAL[b]))
         for a, b in [("Customer Escalations Analyst", "Payroll Specialist"), ("Customer Escalations Analyst", "Logistics Coordinator"), ("Payroll Specialist", "Logistics Coordinator")]]
out["d08"] = {"new_totals": new_tot, "rows": rows, "pairs": pairs}
# a panel of three scoring a new role in degrees
panel = [{"skills": 3, "effort": 2, "responsibility": 2, "working_conditions": 2},
         {"skills": 3, "effort": 3, "responsibility": 2, "working_conditions": 2},
         {"skills": 2, "effort": 2, "responsibility": 2, "working_conditions": 4}]
pc = panel_consensus(panel); out["panel"] = pc | {"total": total(pc["points"]), "grade": grade_for(total(pc["points"]))}
# architecture validation
jobs = [Job("KR-101", "Payroll Specialist", "Finance Operations", "P", "P3", 8, "v4"),
        Job("KR-102", "Logistics Coordinator", "Supply Chain", "P", "P3", 8, "v2"),
        Job("KR-103", "Customer Escalations Analyst", "Service", "P", "P3", 8, "v3"),
        Job("KR-104", "Payroll Specialist", "Finance Operations", "P", "P4", 9, "v1"),
        Job("KR-105", "Team Lead, Service", "Service", "M", "P2", 8, ""),]
out["validate"] = validate_architecture(jobs)
# JD matching against three benchmark descriptions (synthetic texts written for this example)
BM = {"BM-PAY-03": "process payroll for employees calculate gross to net pay deductions tax and social insurance reconcile payroll registers resolve pay queries",
      "BM-LOG-03": "coordinate inbound and outbound shipments schedule carriers track deliveries manage warehouse stock and transport documents",
      "BM-CSE-03": "handle escalated customer complaints investigate root causes negotiate resolutions with customers and internal teams de-escalate difficult conversations"}
bm_tok = {k: normalise_jd(v)["tokens"] for k, v in BM.items()}
JD = {"KR-103 v3": "Sr. Customer Escalations Analyst. Handle escalated complaints from key customers, investigate root causes with ops and finance, negotiate resolutions and de-escalate difficult calls. We offer great benefits. Equal opportunity employer.",
      "KR-101 v4": "Payroll Spec. Run monthly payroll for 1,200 employees in Poland: gross to net, ZUS and tax deductions, reconcile registers, answer pay queries.",
      "KR-199 v1": "Operations analyst supporting service and logistics teams with reports and process improvement."}
out["match"] = {k: {"norm": normalise_jd(v)["level_cues"], **match(normalise_jd(v)["tokens"], bm_tok)} for k, v in JD.items()}
out["crosswalk"] = {k: check_crosswalk(v) for k, v in CROSSWALK.items()}
# skills graph
T = date(2027, 11, 1)
st = Store({"payroll.gross_to_net": {"label": "calculate wages (gross to net)", "pace": "stable", "esco_uri": None},
            "payroll.pl_zus": {"label": "Polish social insurance (ZUS) contributions", "pace": "fast", "esco_uri": None},
            "data.sql": {"label": "SQL", "pace": "fast", "esco_uri": None},
            "cert.cpp": {"label": "payroll certification (synthetic)", "pace": "fast", "esco_uri": None}})
st.add(Evidence("E1", "payroll.gross_to_net", 3, "manager_confirmed", "review-2026-H2", date(2026, 12, 10), by="M3"), "M3")
st.add(Evidence("E1", "payroll.gross_to_net", 2, "self_declared", "profile-2024", date(2024, 2, 1), by="E1"), "E1")
st.add(Evidence("E1", "payroll.pl_zus", 3, "self_declared", "profile-2024", date(2024, 2, 1), by="E1"), "E1")
st.add(Evidence("E1", "cert.cpp", 3, "certification", "CERT-88213", date(2024, 9, 1), valid_until=date(2027, 8, 31)), "feed")
st.add(Evidence("E1", "data.sql", 2, "assessment", "assess-0412", date(2027, 3, 3), by="L&D"), "L&D")
out["levels"] = {s: current_level(st, "E1", s, T) for s in st.skills}
r1 = infer(st, "E1", "data.sql", 3, [{"source": "completed_course", "ref": "LMS-SQL-ADV-2027-10"}, {"source": "project_record", "ref": "PRJ-PAYAUDIT-7"}], T)
r2 = infer(st, "E1", "payroll.pl_zus", 4, [{"source": "chat_content", "ref": "teams-msgs"}], T)
out["infer"] = [str(r1.status) + " " + r1.ref if isinstance(r1, Evidence) else r1, r2]
acc = respond(st, r1, "E1", "correct", T, level=2)
out["after_correct"] = current_level(st, "E1", "data.sql", T)
r3 = infer(st, "E1", "payroll.gross_to_net", 4, [{"source": "job_history", "ref": "HRIS-roles"}], T)
respond(st, r3, "E1", "decline", T)
out["after_decline"] = infer(st, "E1", "payroll.gross_to_net", 4, [{"source": "job_history", "ref": "HRIS-roles"}], date(2028, 3, 1))
mgr_ev = [e for e in st.evidence if e.ref == "review-2026-H2"][0]
out["dispute"] = dispute(st, mgr_ev, "E1", "level reflects only Q4 close; I ran year-end alone")
out["gaps"] = gaps(st, "E1", {"payroll.gross_to_net": 3, "payroll.pl_zus": 3, "data.sql": 3, "cert.cpp": 3}, T)
out["log_len"] = len(st.log)
json.dump(out, open("job_skills_output.json", "w"), indent=1, default=str)
print(json.dumps(out, default=str)[:5000])
