"""Print every number the added Chapter 36 sections use (synthetic; no model is called)."""
import json, os
import t36_data as D
import t36_pack as PK
import t36_kri as K
import t36_hcd as H
import t36_genai as G

HERE = os.path.dirname(os.path.abspath(__file__))
out, js = [], {}
say = out.append

say("== board pack bound to its records (frozen 2028-07-11; synthetic)")
pack = PK.bind(D.PACK_NUMBERS, D.RECORDS, D.BASE_CASE_WEIGHT)
for r in pack:
    say(f"   p{r['page']}  {r['weight']:.1f}  {r['status']:<10} {r['id']} {r['record']:<20} sha {r['sha']}")
pages = {p: "present" for p in D.PAGES_REQUIRED}
pages["named_human_scope"] = "scope last stated February 2027, two systems; five promised"
p_frozen = PK.pack_problems(pack, D.RECORDS, pages, D.PAGES_REQUIRED)
p_meeting = PK.pack_problems(pack, D.RECORDS_AT_MEETING, pages, D.PAGES_REQUIRED)
say(f"   checks at freeze: {len(p_frozen)} problems")
say(f"   checks on the meeting morning: {len(p_meeting)} problem" + "".join(f"\n      {p}" for p in p_meeting))
no_scope = dict(pages, named_human_scope="0 this week")
say("   same pack with the scope line dropped: " + "; ".join(PK.pack_problems(pack, D.RECORDS, no_scope, D.PAGES_REQUIRED)))
# a production reading arrives for Australia formats before the next pack (synthetic)
nxt = [(n, l, "measured" if n == "N05" else s, rid, o) for n, l, s, rid, o in D.PACK_NUMBERS]
rg = PK.regrades(pack, PK.bind(nxt, D.RECORDS, D.BASE_CASE_WEIGHT))
say("   re-grades into the next pack: " + "; ".join(f"{i} {a} -> {b}, page {p} -> {q}" for i, a, b, p, q in rg))
js["pack"] = {"rows": pack, "problems_frozen": p_frozen, "problems_meeting": p_meeting, "regrades": rg}

say("== what a zero is worth (named-human count; synthetic denominators)")
weeks = ((D.ZERO_END - D.ZERO_START).days // 7) + 1
n_in = weeks * D.IN_SCOPE_PER_WEEK
ub = K.zero_upper_bound(n_in)
need = K.trials_to_rule_out(D.TARGET_RATE)
cov = K.coverage(D.IN_SCOPE_PER_WEEK, D.OUT_OF_SCOPE_PER_WEEK)
say(f"   weeks of zeros {weeks}; decisions in scope {n_in:,}")
say(f"   95% upper bound on the rate in scope: {ub * 100000:.2f} per 100,000 (rule of three: {3 / n_in * 100000:.2f})")
say(f"   decisions needed to rule out 1 in 10,000: {need:,} ({need / D.IN_SCOPE_PER_WEEK:.1f} weeks in scope)")
say(f"   share of consequential decisions the count can see: {cov:.1%}; the other {1 - cov:.1%} have no bound")
say(f"   the February 2027 weekend: 412 of 412 without a named human")
js["zero"] = {"weeks": weeks, "n_in": n_in, "ub": ub, "need": need, "coverage": cov}

say("== when a count is a signal (readback-mismatch reversals per 10,000 controlled actions; synthetic)")
uc = K.u_chart(D.REVERSALS, D.ACTIONS)
for q, c, n, r in zip(D.QUARTERS, D.REVERSALS, D.ACTIONS, uc):
    say(f"   {q} {c:>3} of {n:,}: {r['rate']:.2f} (limits {r['lcl']:.2f} to {r['ucl']:.2f}){'  SIGNAL' if r['signal'] else ''}")
i4 = D.QUARTERS.index("2027Q4")
say(f"   2027Q4 against the other quarters: P(X >= {D.REVERSALS[i4]}) = {K.leave_one_out(D.REVERSALS, D.ACTIONS, i4):.1e}")
ucc = K.u_chart(D.CAUSES, D.ACTIONS)
say("   counted by cause: " + "; ".join(f"{q} {c}{' SIGNAL' if r['signal'] else ''}" for q, c, r in zip(D.QUARTERS, D.CAUSES, ucc)))
say(f"   2027Q4 by cause against the other quarters: P(X >= {D.CAUSES[i4]}) = {K.leave_one_out(D.CAUSES, D.ACTIONS, i4):.2f}")
js["u"] = {"records": uc, "causes": ucc, "p_records": K.leave_one_out(D.REVERSALS, D.ACTIONS, i4),
           "p_causes": K.leave_one_out(D.CAUSES, D.ACTIONS, i4)}

say("== human capital numbers for disclosure (FY2027; synthetic employee file)")
rows = D.employees()
end = D.FY_END
g = H.headcount_by(rows, end, "gender")
say(f"   headcount 31 Dec 2027: {sum(g.values()):,} (M {g['M']:,}, F {g['F']:,}, other {g['O']}, not reported {g['NR']})")
cty = H.headcount_by(rows, end, "country")
say("   by country: " + ", ".join(f"{c} {n:,}" for c, n in cty.most_common()))
ct = H.headcount_by(rows, end, "contract")
say(f"   permanent {ct['permanent']:,}, temporary {ct['temporary']:,}, non-guaranteed hours {ct['non_guaranteed']:,}")
t_ends = H.turnover_permanent(rows, D.FY_START, end, "ends")
t_mon = H.turnover_permanent(rows, D.FY_START, end, "monthly")
say(f"   turnover of permanent employees: {t_ends[0]:,} leavers; average by opening and closing {t_ends[1]:,.0f} -> {t_ends[2]:.2%}; by month-ends {t_mon[1]:,.0f} -> {t_mon[2]:.2%}")
gpg = H.gender_pay_gap(rows, end); rr = H.remuneration_ratio(rows, end)
say(f"   gender pay gap (mean hourly, unadjusted): {gpg:.1%}")
say(f"   annual total remuneration ratio: {rr:.0f} to 1")
hc, fte = H.fte_gap(rows, end)
say(f"   headcount {hc:,} against FTE {fte:,}: difference {hc - fte:,.1f}, explained by part-time contracts")
tab = {}
for r in H.on_roll(rows, end):
    tab.setdefault(r["country"], {}).setdefault(r["gender"], 0)
    tab[r["country"]][r["gender"]] += 1
sup = H.suppress(tab, D.SMALL_CELL)
nsup = sum(v is None for cells in sup.values() for v in cells.values())
say(f"   internal country-by-gender table: {nsup} cells suppressed below {D.SMALL_CELL} (with complementary cells)")
say("   ISO 30414:2025 areas with no Hartwell number: " + "; ".join(H.area_gaps()))
js["hcd"] = {"gender": dict(g), "country": dict(cty), "contract": dict(ct), "turnover_ends": t_ends,
             "turnover_monthly": t_mon, "gpg": gpg, "ratio": rr, "hc": hc, "fte": fte, "suppressed": nsup,
             "area_gaps": H.area_gaps(), "table": tab}

say("== NIST AI 600-1 crosswalk (the book's mapping; not a conformity assessment)")
text = open(os.path.join(HERE, "..", "..", "sources", "nist600_flow.txt"), encoding="utf-8").read()
found = G.quotes_found(D.CROSSWALK, text)
for a, q, ctl, ev, st in D.CROSSWALK:
    say(f"   {a:<11} {st:<8} {ev:<17} {ctl}")
say(f"   quotations found in the saved text: {sum(found.values())} of {len(found)}")
tl = G.tally(D.CROSSWALK)
say(f"   mapped {tl['mapped']}, partial {tl['partial']}, gap {tl['gap']}; with operating evidence: {len(G.operating_evidence(D.CROSSWALK))}")
ra = {}
for name, reading, st in D.RISKS_600_1:
    ra[st] = ra.get(st, 0) + 1
say(f"   twelve risks: assessed {ra['assessed']}, partial {ra['partial']}, not assessed {ra['not assessed']}")
js["genai"] = {"found": found, "tally": tl, "risks": ra}

open(os.path.join(HERE, "outputs", "t36_output.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
json.dump(js, open(os.path.join(HERE, "outputs", "t36_output.json"), "w"), indent=1, default=str)
print("\n".join(out))
