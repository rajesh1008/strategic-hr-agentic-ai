"""Figures 32.10-32.12 (synthetic data from outputs/status_output.json)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import cost as K

O = json.load(open("outputs/status_output.json"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})

def box(ax, x, y, w, h, text, fc="#eef3f8", ec="#33506e", fs=10.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, wrap=True,
            fontweight="bold" if bold else "normal")

def arrow(ax, x0, y0, x1, y1, c="#33506e", ls="-"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.5, ls=ls))

# Figure 32.10 architecture
fig, ax = plt.subplots(figsize=(13, 7.2)); ax.set_xlim(0, 13); ax.set_ylim(0, 7.2); ax.axis("off")
box(ax, 0.2, 5.4, 2.3, 1.1, "Statement of work\nor request", fs=10.5)
box(ax, 2.9, 5.4, 2.4, 1.1, "Fact proposer\n(model or stand-in)\nproposes facts only", fc="#fff4e5", ec="#a86400")
box(ax, 5.8, 5.4, 2.4, 1.1, "Named person attests\neach fact\n(confirm, reject, add)")
box(ax, 8.7, 5.4, 4.0, 1.1, "Rule records selected by date\nenacted | guidance | book's hypothetical\neach with its register source")
box(ax, 8.7, 3.4, 4.0, 1.3, "Review packet\ntests, indicators each way, unknowns,\nmisclassification risk, route\nstatus = none", fc="#e9f5ea", ec="#2f6b35")
box(ax, 5.8, 3.4, 2.4, 1.3, "Counsel decides\nand signs\n(status, exemption,\ncore activity)", fc="#e9f5ea", ec="#2f6b35", bold=True)
box(ax, 2.9, 3.4, 2.4, 1.3, "Lifecycle record\nrequested -> reviewed ->\nrepresentatives ->\napproved")
box(ax, 0.2, 3.4, 2.2, 1.3, "Dispatcher\nown credential; signed\napproval bound to record;\nlegal clocks", fc="#f3eefa", ec="#5b3f86")
box(ax, 0.2, 0.5, 5.6, 1.6, "Refused by code\nlabel from a model or proposal  |  unattested fact\nagent moving an engagement  |  Germany without s.99\nunsigned or altered approval  |  past the 18-month maximum\nUK assignment with no equal-terms date", fc="#fdecec", ec="#9b2d2d", fs=10)
box(ax, 6.3, 0.5, 6.4, 1.6, "Clocks fed to the dispatcher\nUK: 12 continuous weeks, breaks carried or reset (AWR reg 7)\nDE: equal pay after 9 months where an agreement deviates;\n18-month maximum; vote after 3 months; s.99 before start\nIN: Part applies at 50 contract labour; core activity -> counsel", fc="#f6f6f6", ec="#555555", fs=10)
arrow(ax, 2.4, 5.95, 2.9, 5.95); arrow(ax, 5.3, 5.95, 5.8, 5.95); arrow(ax, 8.2, 5.95, 8.7, 5.95)
arrow(ax, 10.7, 5.4, 10.7, 4.7); arrow(ax, 8.7, 4.05, 8.2, 4.05); arrow(ax, 5.8, 4.05, 5.3, 4.05); arrow(ax, 2.9, 4.05, 2.4, 4.05)
arrow(ax, 9.5, 2.1, 1.3, 3.4, c="#555555", ls="--")
ax.text(6.5, 6.85, "Status before voice: who decides what a worker is", ha="center", fontsize=14, fontweight="bold")
fig.savefig("diagrams/fig32_10_status_review.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# Figure 32.11 clocks and cost
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"width_ratios": [1.15, 1]})
wk = list(range(0, 53))
flat = [K.uk_agency_cost(w, 362.3188, 410.0, 0.15, 0.20, qualify_week=None)["total"] if w else 0 for w in wk]
awr = [K.uk_agency_cost(w, 362.3188, 410.0, 0.15, 0.20)["total"] if w else 0 for w in wk]
a1.plot(wk, flat, color="#7a7a7a", ls="--", label="Chapter 31 assumption: flat charge")
a1.plot(wk, awr, color="#1f5aa6", lw=2.2, label="Equal basic pay from week 13 (AWR reg 5, 7)")
a1.axvline(12, color="#9b2d2d", lw=1); a1.text(12.6, 2000, "qualifying\nperiod ends", color="#9b2d2d", fontsize=10)
a1.set_xlabel("Weeks of assignment"); a1.set_ylabel("Cumulative charge (GBP, synthetic)")
b = O["borrow"]
a1.set_title(f"UK: 52 weeks costs {b['uk52']['total']:,.0f}, not {b['uk52_flat']['total']:,.0f}\nexpected cost {b['uk52_expected']:,.0f} vs buy {b['ch31_buy']:,.0f}", fontsize=12)
a1.legend(loc="upper left", fontsize=10); a1.grid(alpha=.3)
a2.set_xlim(0, 24.5); a2.set_ylim(0, 5); a2.set_yticks([]); a2.set_xlabel("Months of assignment at the same hirer (Germany)")
a2.barh(4, 9, left=0, color="#9ec5e8"); a2.barh(4, 9, left=9, color="#1f5aa6"); a2.barh(4, 6, left=18, color="#e8b0b0", hatch="//")
a2.text(4.5, 4, "agreement pay", ha="center", va="center", fontsize=10)
a2.text(13.5, 4, "equal pay (s.8(4))", ha="center", va="center", color="white", fontsize=10)
a2.text(21, 4, "not allowed\n(s.1(1b))", ha="center", va="center", fontsize=9.5)
a2.plot([0, 0], [2.6, 3.4], color="#5b3f86", lw=3); a2.text(0.3, 3.0, "council heard under s.99 before start (AUeG s.14(3))", va="center", fontsize=10)
a2.plot([3, 3], [1.6, 2.4], color="#2f6b35", lw=3); a2.text(3.3, 2.0, "may vote in council elections after 3 months (BetrVG s.7)", va="center", fontsize=10)
a2.plot([18, 18], [0.6, 1.4], color="#9b2d2d", lw=3); a2.text(17.7, 1.0, "18-month maximum; gaps of up to\n3 months do not reset it", va="center", ha="right", fontsize=10)
a2.set_title("Germany: the clocks on one agency worker", fontsize=12)
fig.suptitle("Borrowing has legal clocks (synthetic rates; Hartwell fixtures)", fontsize=14, fontweight="bold")
fig.tight_layout(); fig.savefig("diagrams/fig32_11_clocks_cost.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# Figure 32.12 consultation triggers
import textwrap
COL = {"enacted": "#2f6b35", "hypothetical": "#a86400", "unverified": "#9b2d2d", "guidance": "#33506e"}
rows = [("C1 UK", "remove a management layer\n(no dismissals proposed)"), ("C2 DE", "merge two dispatch teams,\nagent-assisted dispatch"),
        ("C3 IN", "payroll automation with\na new shift pattern"), ("C4 US", "agent-assisted dispatch\nfor union field staff"),
        ("C5 NL", "move Rotterdam dispatch\nto Duesseldorf")]
fig, ax = plt.subplots(figsize=(15, 7.4)); ax.set_xlim(0, 15); ax.set_ylim(0, 7.4); ax.axis("off")
y = 6.35
for (cid, what), key in zip(rows, ["C1", "C2", "C3", "C4", "C5"]):
    box(ax, 0.1, y - 0.5, 3.3, 1.0, f"{cid}\n{what}", fs=10)
    tr = O["triggers"][key]; n = max(1, len(tr)); w = (11.4 - 0.15 * (n - 1)) / n; x = 3.55
    for t in tr:
        wrapw = int(w * 9.5)
        txt = "\n".join(textwrap.wrap(t[1], wrapw)[:3])
        box(ax, x, y - 0.5, w, 1.0, f"[{t[2]}]  {t[3]}\n{txt}", fc="white", ec=COL.get(t[2], "#555"), fs=9)
        x += w + 0.15
    y -= 1.25
ax.text(7.5, 7.15, "Organisation design changes and the voice they trigger (a list for counsel, not a conclusion)", ha="center", fontsize=13, fontweight="bold")
fig.savefig("diagrams/fig32_12_triggers.png", dpi=150, bbox_inches="tight"); plt.close(fig)
print("ok")
