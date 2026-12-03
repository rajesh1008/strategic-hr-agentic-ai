"""Figures 33.8-33.11 (synthetic data from outputs/t33_output.json and the modules)."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import t33_data as D, workload as W, learning as L, experiment as E

O = json.load(open("outputs/t33_output.json"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
f = D.FS_US

# 33.8 manager week by span
spans = list(range(8, 21))
parts = ["fixed", "people", "approvals", "hand-offs", "checking", "coaching new starters"]
cols = ["#b8c4d0", "#7d97b3", "#d9822b", "#e7b26b", "#5f8f63", "#9cc49f"]
fig, ax = plt.subplots(figsize=(12, 6.2))
bottom = np.zeros(len(spans))
for p, c in zip(parts, cols):
    v = np.array([W.week(s, f)[p] for s in spans]); ax.bar(spans, v, bottom=bottom, color=c, label=p, edgecolor="white"); bottom += v
ax.axhline(45, color="#9b2d2d", lw=2); ax.text(8.4, 45.6, "45-hour week", color="#9b2d2d")
ax.axvline(14, color="#33506e", ls="--"); ax.text(13.2, 53.2, "span 14 now\n44.4 h", ha="right", color="#33506e")
ax.axvline(17.46, color="#5b3f86", ls=":", lw=2); ax.text(17.6, 53.2, "212 to 170 supervisors\nspan 17.5: 48.3 h", color="#5b3f86")
ax.set_xlabel("direct reports per supervisor (span)"); ax.set_ylabel("hours a week"); ax.set_ylim(0, 57)
ax.set_title("Manager week by span, card v2 (synthetic assumptions)", fontweight="bold")
ax.legend(loc="upper left", ncol=3, fontsize=10, frameon=False, bbox_to_anchor=(0, 0.93))
fig.savefig("diagrams/fig33_08_manager_week.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 33.9 human-agent team flow
def box(ax, x, y, w, h, t, fc, ec, fs=10.2, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.05", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal")
def arr(ax, x0, y0, x1, y1, c="#33506e", ls="-"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.5, ls=ls))
AG = ("#fff4e5", "#a86400"); CO = ("#eef3f8", "#33506e"); HU = ("#e9f5ea", "#2f6b35"); DI = ("#f3eefa", "#5b3f86")
fig, ax = plt.subplots(figsize=(14, 6.6)); ax.set_xlim(0, 14); ax.set_ylim(0, 6.6); ax.axis("off")
box(ax, 0.2, 4.3, 2.2, 1.2, "S1 Agent\ndrafts proposal\n(read-only)", *AG)
box(ax, 2.8, 4.3, 2.2, 1.2, "S2 Code\nruns site checks", *CO)
box(ax, 5.4, 4.3, 2.4, 1.2, "S3 Agent\nwrites card from\ncheck results;\nno recommendation", *AG)
box(ax, 8.2, 4.3, 2.4, 1.2, "S4 Supervisor\ndecides; typed reason\nif a check failed", *HU, bold=True)
box(ax, 11.0, 4.3, 2.8, 1.2, "S5 Code\nre-runs checks\nat approval", *CO)
box(ax, 11.0, 2.3, 2.8, 1.3, "S6 Dispatcher\nown credential; writes\nrota and payroll only\nafter S4 and S5", *DI)
box(ax, 7.6, 2.3, 3.0, 1.3, "S7 HR operations\nweekly sample, 20 per\nregion; reads reasons", *HU)
box(ax, 4.2, 2.3, 3.0, 1.3, "S8 HR operations\nemployee challenge", *HU)
box(ax, 0.2, 2.3, 3.6, 1.3, "S9 HR Shared Services lead\nstop route: halts the agent\nin a safe state", *HU)
arr(ax, 2.4, 4.9, 2.8, 4.9); arr(ax, 5.0, 4.9, 5.4, 4.9); arr(ax, 7.8, 4.9, 8.2, 4.9); arr(ax, 10.6, 4.9, 11.0, 4.9); arr(ax, 12.4, 4.3, 12.4, 3.6)
arr(ax, 11.0, 2.95, 10.6, 2.95, ls="--")
box(ax, 0.2, 0.1, 13.6, 1.75, "Checks in code\nHAT-1 no consequential step held by an agent  |  HAT-2 agents never write  |  HAT-3 writes only by the dispatcher after a human decision\n"
    "HAT-4 decision time budgeted in the decider's week  |  HAT-5 independent sample large enough to see a 5% fault rate\n"
    "HAT-6 at least 8 evidenced decisions a month  |  HAT-7 two holders with authority at every site  |  HAT-8 a named stop route", "#f6f6f6", "#555555", fs=9.6)
ax.text(7, 6.25, "The human-agent team for a leave, shift or overtime proposal (card v2)", ha="center", fontsize=14, fontweight="bold")
ax.text(0.2, 5.75, "orange: agent   blue: code   green: named human   purple: separately authenticated dispatcher", fontsize=10, color="#444444")
fig.savefig("diagrams/fig33_09_team_flow.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 33.10 practice curve
t, ok = L.simulate_practice(212, 20, 240, 0.42, 0.3, 0.55, 0.95, 0.25, D.SEED)
fit = O["learning"]["fit"]; n = np.arange(1, 21)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.5, 5.4))
a1.plot(n, np.median(t, 0), "o", color="#33506e", label="cohort median (synthetic)")
a1.plot(n, fit["t1"] * n ** -fit["b"], "-", color="#d9822b", label=f"Wright fit, b = {fit['b']:.2f}")
a1.axhline(90, color="#2f6b35", ls="--"); a1.text(14, 95, "target 90 s", color="#2f6b35")
a1.set_xlabel("practice decision number"); a1.set_ylabel("seconds per decision"); a1.legend(frameon=False); a1.set_xticks([1, 5, 10, 15, 20])
a1.set_title("Time falls fast", fontweight="bold")
acc = ok.mean(0); lo = [L.wilson(int(ok[:, i].sum()), 212)[0] for i in range(20)]; hi = [L.wilson(int(ok[:, i].sum()), 212)[1] for i in range(20)]
a2.fill_between(n, lo, hi, color="#9cc49f", alpha=0.6, label="Wilson 95% interval")
a2.plot(n, acc, "o-", color="#2f6b35", label="share marked correct")
a2.set_ylim(0.4, 1.0); a2.set_xlabel("practice decision number"); a2.set_ylabel("share marked correct"); a2.set_xticks([1, 5, 10, 15, 20])
a2.set_title("Accuracy is the binding constraint", fontweight="bold"); a2.legend(frameon=False, loc="lower right")
fig.suptitle("Marked practice for the supervisors' plan RS-FS, 212 people x 20 decisions (synthetic)", fontweight="bold")
fig.savefig("diagrams/fig33_10_practice.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 33.11 stepped wedge schedule and power
X = E.sw_schedule(24, 4)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1, 1.1]})
a1.imshow(X, aspect="auto", cmap=matplotlib.colors.ListedColormap(["#eef3f8", "#d9822b"]))
a1.set_xticks(range(5)); a1.set_xticklabels(["P0\nbaseline", "P1", "P2", "P3", "P4"]); a1.set_yticks([2.5, 8.5, 14.5, 20.5]); a1.set_yticklabels(["depots 1-6", "7-12", "13-18", "19-24"])
for y in (5.5, 11.5, 17.5): a1.axhline(y, color="white", lw=2)
a1.set_title("Crossover order: random, by depot\n(orange = card v2.1; 4-week periods)", fontweight="bold")
p0 = 0.119; s2 = p0 * (1 - p0) / 371
effs = np.linspace(0, 0.035, 50)
for c, col in [(8, "#b8c4d0"), (16, "#7d97b3"), (24, "#33506e")]:
    v = E.gls_var(E.sw_schedule(c, 4), s2, 0.02 ** 2); a2.plot(effs * 100, [E.power(e, v) for e in effs], color=col, lw=2, label=f"stepped wedge, {c} depots")
vp = E.gls_var(E.parallel_schedule(24, 5), s2, 0.02 ** 2)
a2.plot(effs * 100, [E.power(e, vp) for e in effs], color="#9b2d2d", ls="--", lw=2, label="parallel, 12 v 12 depots")
a2.axhline(0.8, color="#555555", ls=":"); a2.axvline(2.0, color="#555555", ls=":")
a2.set_xlabel("reduction in approvals despite a failed check (percentage points)"); a2.set_ylabel("power at 5% two-sided")
a2.set_title("Power by design (synthetic assumptions)", fontweight="bold"); a2.legend(frameon=False, loc="lower right", fontsize=10)
fig.savefig("diagrams/fig33_11_stepped_wedge.png", dpi=150, bbox_inches="tight"); plt.close(fig)
print("ok")
