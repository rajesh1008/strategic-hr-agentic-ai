"""Figures 36.6-36.9 (synthetic data from outputs/t36_output.json and the modules)."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import t36_data as D, t36_kri as K

HERE = os.path.dirname(os.path.abspath(__file__))
O = json.load(open(os.path.join(HERE, "outputs", "t36_output.json")))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
GOOD, BAD, NAVY, GREY, AMBER = "#5f8f63", "#c8553d", "#33506e", "#9aa5b1", "#d9a441"
def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "diagrams", name), dpi=110); plt.close(fig)

# 36.6 what a zero is worth: upper bound against decisions observed, and the coverage bar
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"width_ratios": [2.2, 1]})
ns = [1000 * k for k in range(1, 121)]
a1.plot([n / 1000 for n in ns], [K.zero_upper_bound(n) * 100000 for n in ns], color=NAVY, lw=2)
a1.axhline(10, color=BAD, ls="--", lw=1.2); a1.text(2, 11.5, "1 in 10,000 (the rate to rule out)", color=BAD)
need = O["zero"]["need"]; nin = O["zero"]["n_in"]
a1.axvline(need / 1000, color=BAD, lw=1, ls=":"); a1.text(need / 1000 + 1.5, 60, f"{need:,} decisions\n(about 21 weeks)", color=BAD)
a1.plot(nin / 1000, O["zero"]["ub"] * 100000, "o", color=GOOD, ms=9)
a1.annotate(f"73 weeks, {nin:,} decisions:\nbelow {O['zero']['ub'] * 100000:.2f} per 100,000", (nin / 1000, O["zero"]["ub"] * 100000),
            (60, 35), arrowprops={"arrowstyle": "->", "color": GOOD}, color=GOOD)
a1.set_ylim(0, 100); a1.set_xlabel("decisions observed with no event (thousands)"); a1.set_ylabel("95% upper bound per 100,000")
a1.set_title("Zero events: the bound shrinks with the denominator")
cov = O["zero"]["coverage"]
a2.bar([0], [cov * 100], color=GOOD, width=0.5, label="in scope: two systems")
a2.bar([0], [(1 - cov) * 100], bottom=[cov * 100], color=GREY, width=0.5, hatch="//", label="three promised systems: no bound")
a2.text(0, cov * 50, f"{cov:.0%}", ha="center", color="white", fontsize=13)
a2.text(0, cov * 100 + (1 - cov) * 50, f"{1 - cov:.0%}", ha="center", fontsize=13)
a2.set_xticks([]); a2.set_ylim(0, 100); a2.set_ylabel("share of weekly consequential decisions (%)")
a2.set_title("What the zero can see"); a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.03), fontsize=9)
save(fig, "fig36_06_zero.png")

# 36.7 u-chart by record and by cause
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), sharey=False)
for ax, key, counts, title in ((axes[0], "records", D.REVERSALS, "Counted by record"), (axes[1], "causes", D.CAUSES, "Counted by cause")):
    u = O["u"][key]; x = range(len(D.QUARTERS))
    ax.plot(x, [r["rate"] for r in u], "o-", color=NAVY, lw=1.8)
    ax.step(x, [r["ucl"] for r in u], where="mid", color=BAD, ls="--", lw=1.1, label="upper limit")
    ax.step(x, [r["lcl"] for r in u], where="mid", color=BAD, ls=":", lw=1.1, label="lower limit")
    ax.axhline(u[0]["centre"], color=GREY, lw=1, label="centre line")
    for i, r in enumerate(u):
        if r["signal"]:
            ax.plot(i, r["rate"], "s", color=BAD, ms=11, mfc="none"); ax.text(i + 0.1, r["rate"], " signal", color=BAD)
    ax.set_xticks(list(x)); ax.set_xticklabels(D.QUARTERS, rotation=30); ax.set_title(title)
    ax.set_ylabel("per 10,000 controlled actions"); ax.legend(fontsize=9, loc="upper left")
save(fig, "fig36_07_uchart.png")

# 36.8 disclosure: turnover by two averaging methods and headcount against FTE
h = O["hcd"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.6))
a1.bar(["opening and\nclosing average", "twelve month-end\naverage"], [h["turnover_ends"][2] * 100, h["turnover_monthly"][2] * 100], color=[NAVY, AMBER], width=0.55)
for i, v in enumerate([h["turnover_ends"], h["turnover_monthly"]]):
    a1.text(i, v[2] * 100 + 0.15, f"{v[2]:.2%}\n{v[0]:,} / {v[1]:,.0f}", ha="center")
a1.set_ylim(0, 11.5); a1.set_ylabel("turnover of permanent employees (%)"); a1.set_title("Same leavers, two denominators")
a2.bar(["headcount", "FTE"], [h["hc"], h["fte"]], color=[NAVY, GREY], width=0.55)
a2.text(0, h["hc"] + 300, f"{h['hc']:,}", ha="center"); a2.text(1, h["fte"] + 300, f"{h['fte']:,.0f}", ha="center")
a2.set_ylim(0, 42000); a2.set_title("Headcount against FTE, 31 Dec 2027"); a2.set_ylabel("people / full-time equivalents")
save(fig, "fig36_08_disclosure.png")

# 36.9 crosswalk grid
fig, ax = plt.subplots(figsize=(11.5, 5.6))
col = {"mapped": GOOD, "partial": AMBER, "gap": BAD}
for i, (a, q, ctl, ev, st) in enumerate(D.CROSSWALK):
    y = len(D.CROSSWALK) - i
    ax.add_patch(plt.Rectangle((0, y - 0.4), 1.6, 0.8, color=col[st]))
    ax.text(0.8, y, st, ha="center", va="center", color="white", fontsize=10)
    ax.text(1.8, y, a, va="center", fontsize=10, family="DejaVu Sans Mono")
    ax.text(3.9, y, ctl, va="center", fontsize=9)
    ax.text(13.3, y, ev, va="center", fontsize=9.5, color=NAVY)
ax.set_xlim(0, 15.6); ax.set_ylim(0.3, len(D.CROSSWALK) + 0.9); ax.axis("off")
ax.text(1.8, len(D.CROSSWALK) + 0.7, "Action", fontweight="bold"); ax.text(3.9, len(D.CROSSWALK) + 0.7, "Chapter 36 control", fontweight="bold")
ax.text(13.3, len(D.CROSSWALK) + 0.7, "evidence", fontweight="bold")
save(fig, "fig36_09_genai.png")
print("ok")
