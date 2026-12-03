"""Figures 35.8-35.11 (synthetic data from outputs/t35_output.json and the modules)."""
import json, random
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import t35_data as D, release as RL, resilience as RS, pilot as PI, assurance as AS
import crosswalk as X34

O = json.load(open("outputs/t35_output.json"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
GOOD, BAD, NAVY, GREY = "#5f8f63", "#c8553d", "#33506e", "#9aa5b1"

# 35.8 canary: SPRT paths for a good and a bad release
c = D.CANARY
lo, hi = RL.sprt_bounds(c["alpha"], c["beta"])
fig, ax = plt.subplots(figsize=(11, 5.4))
rng = random.Random(D.SEED)
for p, col, ls, lab in ((0.01, GOOD, "-", "true defect rate 1% (good release)"), (0.04, BAD, "--", "true defect rate 4% (bad release)")):
    for k in range(6):
        s, xs, ys = 0.0, [0], [0.0]
        for n in range(1, 400):
            s += RL.llr_step(1 if rng.random() < p else 0, c["p0"], c["p1"])
            xs.append(n); ys.append(s)
            if s >= hi or s <= lo:
                break
        ax.plot(xs, ys, color=col, ls=ls, lw=1.6, label=lab if k == 0 else None)
        ax.plot(xs[-1], ys[-1], "x" if s >= hi else "o", color=col, ms=8, mfc="none" if s < hi else col)
ax.axhline(hi, color=BAD, lw=1); ax.axhline(lo, color=GOOD, lw=1)
ax.text(275, hi + 0.15, f"stop: propose rollback to the stop holder ({hi:.2f})", ha="right", color=BAD, fontsize=10)
ax.text(275, lo - 0.45, f"pass: propose the next stage to the product owner ({lo:.2f})", ha="right", color=GOOD, fontsize=10)
ax.axvline(O["canary"]["fixed"][0], color=GREY, ls=":", lw=1.5)
ax.text(O["canary"]["fixed"][0] + 3, 0.5, f"fixed test: {O['canary']['fixed'][0]} gradings", color="#555", fontsize=10)
ax.set_xlim(0, 280); ax.set_ylim(lo - 1.2, hi + 1.0)
ax.set_xlabel("independently graded canary replies"); ax.set_ylabel("cumulative log-likelihood ratio")
ax.set_title("Sequential canary for release 2028.04: six simulated paths each (synthetic)", fontweight="bold", fontsize=12)
ax.legend(loc="lower left", fontsize=10, frameon=False)
fig.tight_layout(); fig.savefig("diagrams/fig35_08_canary.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 35.9 recovery targets and the human route when AskHartwell stops
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw={"width_ratios": [1.1, 1]})
ids = list(D.SERVICES)[::-1]
rto = [O["targets"][k]["rto_h"] for k in ids]; man = [D.SERVICES[k]["manual"] for k in ids]
a1.barh(ids, rto, color=NAVY, label="RTO: latest switch to the manual route")
a1.barh(ids, man, left=rto, color="#e7b26b", hatch="//", edgecolor="#7a5a1d", label="time the manual route needs")
for i, k in enumerate(ids):
    s = D.SERVICES[k]
    tag = "" if O["targets"][k]["rpo_ok"] else "   RPO not met"
    a1.text(s["mtd"] + 1, i, f"MTD {s['mtd']} h{tag}", va="center", fontsize=9.5, color=BAD if tag else "#333")
a1.set_yticks(range(len(ids))); a1.set_yticklabels([f"{k} {D.SERVICES[k]['name']}" for k in ids], fontsize=9.5)
a1.set_xlim(0, 105); a1.set_xlabel("hours from the start of an outage")
a1.set_title("Recovery targets from harm clocks (assumptions)", fontweight="bold", fontsize=11)
a1.legend(loc="lower right", fontsize=9, frameon=False)
hrs = list(range(24))
b = [RS.surge(h)["advisers_before"] for h in hrs]; a = [RS.surge(h)["advisers_after"] for h in hrs]
a2.step(hrs, b, where="mid", color=NAVY, lw=2, label="advisers needed, agent running")
a2.step(hrs, a, where="mid", color=BAD, lw=2, ls="--", label="advisers needed, agent stopped")
a2.fill_between(hrs, b, [x + D.RESERVE_ADVISERS for x in b], step="mid", color=GOOD, alpha=0.18, hatch="..", label=f"cross-trained reserve ({D.RESERVE_ADVISERS})")
a2.set_xlim(-0.5, 23.5); a2.set_xticks(range(0, 24, 3)); a2.set_xlabel("hour (UTC)"); a2.set_ylabel("advisers on the human route")
a2.set_title("If AskHartwell stops: 80% of enquiries answered\nwithin 20 minutes (Chapter 34 standard)", fontweight="bold", fontsize=11)
a2.legend(loc="upper left", fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig("diagrams/fig35_09_resilience.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 35.10 pilot decision map
cs = np.round(np.arange(0.20, 0.801, 0.02), 2); ms = np.round(np.arange(0.0, 0.101, 0.01), 2)
npair, ncont = O["pilot"]["pairs"], O["pilot"]["n_contain"]
grid = PI.decision_map(cs, ms, npair, ncont)
code = {"start the hybrid move": 0, "extend the pilot; the range straddles break-even": 1, "do not move; re-decide the design": 2}
Z = np.array([[code[g["move"]] for g in row] for row in grid])
fig, ax = plt.subplots(figsize=(11.5, 5.2))
cols = [GOOD, "#e7b26b", BAD]; hatches = ["", "//", "xx"]
for (i, j), v in np.ndenumerate(Z):
    ax.add_patch(plt.Rectangle((cs[j] - 0.01, ms[i] - 0.005), 0.02, 0.01, facecolor=cols[v], hatch=hatches[v], edgecolor="white", lw=0.4))
    if grid[i][j]["central"].startswith("centralised eligible"):
        ax.plot(cs[j], ms[i], "s", color="white", ms=5, mec="#222")
ax.axhline(O["pilot"]["threshold"], color="#222", ls=":", lw=1.2)
ax.text(0.205, O["pilot"]["threshold"] + 0.002, f"centralised threshold {O['pilot']['threshold']:.1%}", fontsize=9.5)
ax.set_xlim(0.19, 0.81); ax.set_ylim(-0.005, 0.105)
ax.set_xlabel("containment measured in the pilot"); ax.set_ylabel(f"central miss share in {npair} replayed pairs")
ax.set_title("DR-34-02 pilot: what the pre-set rule decides (synthetic; no pilot has run)", fontweight="bold", fontsize=12)
ax.legend(handles=[Patch(facecolor=GOOD, label="start the hybrid move"), Patch(facecolor="#e7b26b", hatch="//", label="extend the pilot"),
                   Patch(facecolor=BAD, hatch="xx", label="do not move; re-decide"),
                   plt.Line2D([], [], marker="s", ls="", color="white", mec="#222", label="centralised also eligible")],
          loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4, fontsize=9.5, frameon=False)
fig.tight_layout(); fig.savefig("diagrams/fig35_10_pilot.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 35.11 crosswalk before and after
before = X34.coverage(); after = AS.coverage()
subs = list(after)
fig, ax = plt.subplots(figsize=(9.5, 8.2))
style = {"mapped": (GOOD, ""), "partial": ("#e7b26b", "//"), "gap": (BAD, "xx"), "absent": ("#eeeeee", "")}
for i, sc in enumerate(subs):
    for j, cov in enumerate((before, after)):
        st = cov[sc]["status"] if sc in cov else "absent"
        f, h = style[st]
        ax.add_patch(plt.Rectangle((j, len(subs) - 1 - i), 0.95, 0.9, facecolor=f, hatch=h, edgecolor="white"))
        ax.text(j + 0.475, len(subs) - 1 - i + 0.45, "not in Ch 34 table" if st == "absent" else st, ha="center", va="center", fontsize=9, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
ax.set_yticks([len(subs) - 1 - i + 0.45 for i in range(len(subs))]); ax.set_yticklabels(subs, fontsize=9.5)
ax.set_xticks([0.475, 1.475]); ax.set_xticklabels(["Chapter 34 (21 controls)", f"with Chapter 35 ({len(AS.CONTROLS)} controls)"])
ax.set_xlim(0, 2); ax.set_ylim(0, len(subs)); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.set_title("NIST AI RMF 1.0 subcategories: the book's mapping,\nnot a conformity assessment (synthetic company)", fontweight="bold", fontsize=11.5)
fig.tight_layout(); fig.savefig("diagrams/fig35_11_crosswalk.png", dpi=150, bbox_inches="tight"); plt.close(fig)
print("4 figures")
