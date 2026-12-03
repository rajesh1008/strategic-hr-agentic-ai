"""Figures 34.7-34.10 (synthetic data from outputs/t34_output.json and the modules)."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import t34_data as D, human_route as HR, economics as E
from erlang import servers_for

O = json.load(open("outputs/t34_output.json"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
COL = {"centralised": "#33506e", "federated": "#d9822b", "hybrid": "#5f8f63"}

# 34.7 function cost and the fixed layer per employee
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw={"width_ratios": [1.15, 1]})
parts = O["function"]["parts"]
names = list(parts); vals = np.array([parts[k] for k in names]) / 1e6
a1.barh(names[::-1], vals[::-1], color=["#9cc49f", "#5f8f63", "#e7b26b", "#d9822b", "#7d97b3", "#33506e"][::-1])
for i, v in enumerate(vals[::-1]):
    a1.text(v + 0.4, i, f"${v:.1f}m", va="center")
a1.set_xlim(0, 44); a1.set_xlabel("US$ million a year")
a1.set_title(f"HR function cost, April 2028 design: ${O['function']['total']/1e6:.1f}m\n${O['function']['per_employee']:,.0f} per employee (synthetic)", fontweight="bold", fontsize=11)
ns = [c[0] for c in O["curve"]]; cs = [c[1] for c in O["curve"]]
a2.plot(ns, cs, "o-", color="#9b2d2d", lw=2)
for n, c, lab in zip(ns, cs, ["Ashby & Lowe size", "Straits Ledger size", "Lakemont size", "Hartwell"]):
    last = n == ns[-1]
    a2.annotate(f"{lab}\n{n:,}: ${c:,.0f}", (n, c), textcoords="offset points", xytext=(-8, 10) if last else (8, 6),
                ha="right" if last else "left", fontsize=9.5)
a2.set_xscale("log"); a2.set_yscale("log"); a2.set_xlim(250, 120000); a2.set_ylim(15, 6000)
a2.set_xlabel("employees (log scale)"); a2.set_ylabel("US$ per employee a year (log scale)")
a2.set_title("Hartwell's fixed oversight and platform layer\ncarried at smaller sizes (illustrative)", fontweight="bold", fontsize=11)
fig.tight_layout(); fig.savefig("diagrams/fig34_07_function_cost.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 34.8 advisers by UTC hour, three designs
fig, axs = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
t = D.TARGET_WAIT_MIN / 60
for ax, m in zip(axs, D.MODELS):
    stack = {}
    for h in range(24):
        for name, lam, aht, unit in HR.pools(m, h):
            stack.setdefault(name, np.zeros(24))[h] = servers_for(lam, aht, t, D.TARGET_SL)
    bottom = np.zeros(24)
    cmap = plt.get_cmap("tab20")
    for i, (name, v) in enumerate(sorted(stack.items())):
        ax.bar(range(24), v, bottom=bottom, color=cmap(i % 20), label=name, edgecolor="white", lw=0.4); bottom += v
    s = O["models"][m]["staffing"]
    ax.set_title(f"{m}: {s['fte']:.1f} FTE, ${s['cost']/1e6:.2f}m a year", fontweight="bold", fontsize=11)
    ax.set_xlabel("hour (UTC)"); ax.set_xticks(range(0, 24, 3))
    ax.legend(fontsize=7.5, ncol=2, frameon=False, loc="upper left")
axs[0].set_ylabel("advisers on duty"); axs[0].set_ylim(0, 24)
fig.suptitle("Human route staffing for 80% of hand-offs reaching a person within 20 minutes (synthetic assumptions)", fontweight="bold")
fig.tight_layout(); fig.savefig("diagrams/fig34_08_human_route.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 34.9 comparison: measures and rank probabilities
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw={"width_ratios": [1.3, 1]})
crit = ["annual cost", "local-law misses", "days to complete a fix", "separation breaks", "drift region-days"]
fmt = {"annual cost": lambda v: f"${v/1e6:.2f}m", "local-law misses": lambda v: f"{v:.2f}",
       "days to complete a fix": lambda v: f"{v:.1f}", "separation breaks": lambda v: f"{v:.0f}",
       "drift region-days": lambda v: f"{v:.0f}"}
M = np.array([[O["models"][m]["measures"][c] for c in crit] for m in D.MODELS])
norm = M / np.where(M.max(0) == 0, 1, M.max(0))
a1.imshow(norm, cmap="OrRd", vmin=0, vmax=1.2, aspect="auto")
for i, m in enumerate(D.MODELS):
    for j, c in enumerate(crit):
        a1.text(j, i, fmt[c](M[i, j]), ha="center", va="center", fontsize=10.5)
a1.set_xticks(range(5)); a1.set_xticklabels(["annual cost\n(incl. one-off/3)", "local-law\nmisses a year", "days for a fix\nto reach all", "separation\nbreaks", "drift\nregion-days"], fontsize=9.5)
a1.set_yticks(range(3)); a1.set_yticklabels(D.MODELS)
a1.add_patch(plt.Rectangle((0.5, -0.5), 1, 3, fill=False, ec="#9b2d2d", lw=2.5))
a1.text(1, -0.62, "tolerance: at most 1 a year", ha="center", va="bottom", color="#9b2d2d", fontsize=9.5)
a1.set_title("Five measures, lower is better (darker = worse)\n", fontweight="bold", fontsize=11)
x = np.arange(3); w = 0.38
u = [O["rank_unscreened"]["wins"][m] for m in D.MODELS]; s_ = [O["rank_screened"]["wins"][m] for m in D.MODELS]
a2.bar(x - w / 2, u, w, color="#b8c4d0", label="weighted sum only")
a2.bar(x + w / 2, s_, w, color=[COL[m] for m in D.MODELS], label="misses tolerance applied first")
for i in range(3):
    a2.text(x[i] - w / 2, u[i] + 0.02, f"{u[i]:.0%}", ha="center", fontsize=10)
    a2.text(x[i] + w / 2, s_[i] + 0.02, f"{s_[i]:.0%}", ha="center", fontsize=10, fontweight="bold")
a2.set_xticks(x); a2.set_xticklabels(D.MODELS); a2.set_ylim(0, 1.1); a2.set_ylabel("share of 400 draws ranked first")
a2.legend(frameon=False, fontsize=9.5, loc="upper center")
a2.set_title("Which design ranks first under uncertainty", fontweight="bold", fontsize=11)
fig.tight_layout(); fig.savefig("diagrams/fig34_09_comparison.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 34.10 NPV against containment, and the tornado
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.4))
cs = np.linspace(0.2, 0.8, 25)
for m in D.MODELS:
    a1.plot(cs * 100, [E.npv(m, c)["npv"] / 1e6 for c in cs], color=COL[m], lw=2.2, label=m)
a1.axhline(0, color="black", lw=0.8)
a1.axvline(40, color="#555", ls="--"); a1.text(40.6, -2.6, "planning\nassumption 40%", fontsize=9)
a1.axvline(60, color="#9b2d2d", ls=":", lw=2); a1.text(60.6, -2.6, "vendor claim 60%\n(Claimed, unmeasured)", color="#9b2d2d", fontsize=9)
be = O["models"]["hybrid"]["break_even"]
a1.plot([be * 100], [0], "D", color=COL["hybrid"], ms=9); a1.text(be * 100 + 0.8, 0.5, f"hybrid first\ngoes negative {be:.1%}", color=COL["hybrid"], fontsize=9.5)
a1.set_xlabel("containment at tier 0 (%)"); a1.set_ylabel("36-month NPV against as-is, US\\$ million (modelled)")
a1.legend(frameon=False, loc="lower left"); a1.set_title("The better the agent, the less the redesign is worth\n", fontweight="bold", fontsize=11)
tor = O["tornado"][:6]
labels = [t[0] for t in tor][::-1]; lo = [t[1] / 1e3 for t in tor][::-1]; hi = [t[2] / 1e3 for t in tor][::-1]
y = np.arange(len(labels))
a2.barh(y, lo, color="#7d97b3", label="input 25% lower"); a2.barh(y, hi, color="#d9822b", label="input 25% higher")
a2.axvline(0, color="black", lw=0.8); a2.set_yticks(y); a2.set_yticklabels(labels)
a2.set_xlabel("change in hybrid NPV, US\\$ thousand (base \\${:.2f}m)".format(O["models"]["hybrid"]["npv"]["npv"] / 1e6))
a2.legend(frameon=False, fontsize=9.5, loc="lower right"); a2.set_title("What moves the hybrid's NPV most", fontweight="bold", fontsize=11)
fig.tight_layout(); fig.savefig("diagrams/fig34_10_npv.png", dpi=150, bbox_inches="tight"); plt.close(fig)
print("ok")
