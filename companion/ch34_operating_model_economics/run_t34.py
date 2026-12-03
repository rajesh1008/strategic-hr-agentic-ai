"""Print every number the added Chapter 34 sections use (synthetic; no model is called)."""
import json
import t34_data as D
import erlang as ER
import human_route as HR
import ownership as O
import latency as L
import economics as E
import mcda as M
import crosswalk as X

out, js = [], {}
say = out.append
money = lambda x: f"${x:,.0f}"

f = E.function_cost()
say("== HR function cost, April 2028 design (synthetic, USD a year)")
for k, v in f["parts"].items():
    say(f"   {k:<40} {money(v):>12}")
say(f"   {'total':<40} {money(f['total']):>12}")
say(f"   cost per employee {money(f['per_employee'])}; HR per 100 employees: employed {f['ratio_employed']:.2f}, "
    f"with capability centre {f['ratio_with_gcc']:.2f}, with outsourced seats {f['ratio_with_bpo']:.2f}")
fixed = E.PLATFORM_HR_SHARE + O.monthly_hours("centralised")["total"] * 12 * D.OVERSIGHT_COST_PER_H
curve = E.per_employee_curve(fixed, 0.0, [410, 1250, 9200, 38000])
say("   fixed oversight and platform layer per employee: " + "; ".join(f"{n:,}: {money(c)}" for n, c in curve))
js["function"] = f; js["fixed_layer"] = fixed; js["curve"] = curve

say("== pooling at one hour when all six regions are open (generalist hand-offs, 18 min, 80% in 20 min)")
loads = [HR.hourly_rate(r, D.CONTAINMENT) * (1 - r["spec"]) * D.AHT_GEN_MIN / 60 for r in D.REGIONS.values()]
pg = ER.pooling_gain(loads, D.AHT_GEN_MIN / 60, D.TARGET_WAIT_MIN / 60, D.TARGET_SL)
a = sum(loads)
c = ER.servers_for(a / (D.AHT_GEN_MIN / 60), D.AHT_GEN_MIN / 60, D.TARGET_WAIT_MIN / 60, D.TARGET_SL)
b = ER.beta(c, a)
say(f"   offered load {a:.2f} erlangs; separate queues {pg['separate']} advisers, one pool {pg['pooled']}; "
    f"pooled beta {b:.2f}, P(wait) {ER.erlang_c(c, a):.3f}, Halfin-Whitt limit {ER.halfin_whitt_wait(b):.3f}")
js["pooling"] = {"load": a, **pg, "beta": b, "p_wait": ER.erlang_c(c, a), "hw": ER.halfin_whitt_wait(b)}

say("== human route by design, hour by hour in UTC (containment 40% assumed; vendor's 60% is Claimed)")
js["models"] = {}
for m in D.MODELS:
    s = HR.staffing(m)
    oh = O.monthly_hours(m)
    lat = L.per_year(m)
    js["models"][m] = {"staffing": s, "oversight": oh, "posts": O.owner_posts(m),
                       "breaks": O.separation_breaks(m), "latency": lat,
                       "run": E.run_cost(m), "one_off": E.one_off(m), "npv": E.npv(m),
                       "break_even": E.break_even_containment(m), "measures": M.measures(m)}
    say(f"   {m:<12} advisers {s['fte']:5.1f} FTE  human route {money(s['cost']):>11}  "
        f"oversight {oh['total']:5.0f} h/month  owners {O.owner_posts(m):2d}  breaks {sum(O.separation_breaks(m).values()):2d}")
    say(f"   {'':<12} fix reaches all regions {lat['days_to_complete']:.1f} days; drift {lat['drift_region_days']:.0f} region-days; "
        f"local-law misses {lat['local_misses']:.2f} a year")
base = E.as_is()
js["as_is"] = base
say(f"   as-is (regional human route, central ownership): {money(base['total'])} a year")

say("== transition, 36 months at 8% (modelled savings; none measured)")
for m in D.MODELS:
    n = js["models"][m]["npv"]; o = js["models"][m]["one_off"]; be = js["models"][m]["break_even"]
    say(f"   {m:<12} run saving {money(n['annual_modelled_saving']):>12}  one-off {money(o['total']):>11}  "
        f"starts month {n['start_month']}  NPV {money(n['npv']):>12}  break-even containment "
        + (("positive" if n["npv"] > 0 else "negative") + " throughout 0-95%" if be is None else f"first negative at {be:.1%}"))
    js["models"][m]["crossings"] = E.npv_crossings(m)
say("   hybrid NPV sign changes at containment: " + ", ".join(f"{x:.1%}" for x in js["models"]["hybrid"]["crossings"]))
torn = E.tornado("hybrid")
js["tornado"] = torn
say("   hybrid NPV, each input -25% / +25%: " + "; ".join(f"{l} {lo/1e3:+,.0f}k/{hi/1e3:+,.0f}k" for l, lo, hi in torn[:4]))

say("== weighted comparison (weights: cost .30, misses .25, days .15, breaks .20, drift .10)")
ms = {m: M.measures(m) for m in D.MODELS}
sc = M.scores(ms, M.BASE_W)
say("   scores: " + ", ".join(f"{m} {v:.3f}" for m, v in sc.items()))
rp = M.rank_probabilities(400)
rs = M.rank_probabilities(400, max_misses=M.MAX_MISSES)
js["scores"] = sc; js["rank_unscreened"] = rp; js["rank_screened"] = rs
say("   400 draws, weighted sum only: " + ", ".join(f"{k} {v:.1%}" for k, v in rp["wins"].items() if k != "None"))
say("   eligible (misses <= 1 a year): " + ", ".join(f"{k} {v:.1%}" for k, v in rs["eligible"].items()))
say("   400 draws, screened first:     " + ", ".join(f"{k} {v:.1%}" for k, v in rs["wins"].items() if k != "None"))
thr = M.miss_rate_threshold("centralised")
js["miss_threshold"] = thr
say(f"   centralised is eligible only if its miss rate per affected change is at most {thr:.1%} (assumed {D.P_MISS['centralised']:.0%})")

say("== NIST AI RMF 1.0 crosswalk (book's mapping; not a conformity assessment)")
cov = X.coverage()
js["crosswalk"] = cov; js["crosswalk_problems"] = X.check()
for st in ("mapped", "partial", "gap"):
    ks = [k for k, v in cov.items() if v["status"] == st]
    say(f"   {st:<8} {len(ks):2d}: " + ", ".join(ks))
say(f"   controls {len(X.CONTROLS)}; crosswalk problems {len(X.check())}")

txt = "\n".join(out)
open("outputs/t34_output.txt", "w", encoding="utf-8").write(txt + "\n")
json.dump(js, open("outputs/t34_output.json", "w"), indent=1, default=str)
print(txt)
