"""R35 Chapter 31 diagrams. Source of record; SVG plus PNG at 200 dpi.
Charts use the SYNTHETIC outputs in ../outputs/wfp_output.json."""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
TEAL, CORAL, SAND, INK, GREY, BLUE = "#1f6f78", "#d9644a", "#f3e6c8", "#1d1d1d", "#8a8a8a", "#3b5b92"
HERE = os.path.dirname(os.path.abspath(__file__))
O = json.load(open(os.path.join(HERE, "..", "outputs", "wfp_output.json")))
Q = ["now", "28Q3", "28Q4", "29Q1", "29Q2", "29Q3", "29Q4"]

def box(ax, x, y, w, h, text, fc="white", ec=INK, size=10, bold=False, ls="-", hatch=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.6, ls=ls, hatch=hatch))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, fontweight="bold" if bold else "normal",
            bbox=dict(fc="white", ec="none", pad=2.5) if hatch else None)
def arrow(ax, a, b, color=INK, ls="-", lw=1.5):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=lw, color=color, ls=ls))
def save(fig, name):
    p = os.path.join(HERE, name); fig.savefig(p + ".svg"); fig.savefig(p + ".png", dpi=200); plt.close(fig)

# Figure 31.8 Monte Carlo fan ------------------------------------------------
mc = O["monte_carlo"]; b = mc["path_bands"]
fig, ax = plt.subplots(figsize=(12, 6.6))
x = list(range(7))
p10 = [135] + b["p10"]; p50 = [135] + b["p50"]; p90 = [135] + b["p90"]
ax.fill_between(x, p10, p90, color=TEAL, alpha=0.22, label="P10 to P90 of 10,000 simulated paths")
ax.plot(x, p50, color=TEAL, lw=3, label="P50 (median path)")
for case, ls, col in (("base", ":", GREY), ("high", "--", INK)):
    pass
ax.plot(x, [135, 135, 135, 135, 135, 135, 135], color=GREY, lw=1, ls=":")
ax.set_xticks(x); ax.set_xticklabels(Q, fontsize=11)
ax.set_ylabel("roles on payroll (all four sites)", fontsize=11.5); ax.set_ylim(105, 140)
ax.set_title("Figure 31.8 — The plan case with uncertainty shown (synthetic)", fontsize=13.5, fontweight="bold", loc="left")
ax.text(6.05, p10[-1] - 0.3, f"P10 {p10[-1]:.0f}", fontsize=10.5, va="top"); ax.text(6.05, p90[-1] + 0.3, f"P90 {p90[-1]:.0f}", fontsize=10.5, va="bottom")
ax.text(6.05, p50[-1], f"P50 {p50[-1]:.0f}", fontsize=10.5, va="center", color=TEAL, fontweight="bold")
ax.text(0.15, 108.2, f"P(any role at risk by 2029Q4) = {mc['p_any_at_risk']:.1%}  (Monte Carlo s.e. {mc['p_any_se']:.1%})\n"
        f"Mean surplus carried: {mc['carry_mean']:.1f} role-quarters.  Roles, never people.", fontsize=10.5,
        bbox=dict(fc="white", ec=CORAL, lw=1.4))
ax.legend(loc="upper right", fontsize=10.5, frameon=False)
ax.spines[["top", "right"]].set_visible(False); ax.set_xlim(-0.2, 6.8)
save(fig, "fig31_8_monte_carlo_fan")

# Figure 31.9 skills gap ----------------------------------------------------
g = O["skills"]["gap"]
fig, ax = plt.subplots(figsize=(12, 6.4))
style = {"agent_operations": (CORAL, "-", "o"), "data_quality": (BLUE, "-", "s"), "workflow_configuration": (TEAL, "--", "^"), "nl_payroll_rules": (GREY, ":", "d")}
lab = {"agent_operations": "agent operations", "data_quality": "data quality", "workflow_configuration": "workflow configuration", "nl_payroll_rules": "Dutch payroll rules"}
for k, v in g.items():
    c, ls, m = style[k]; ax.plot(range(1, 7), v, color=c, ls=ls, marker=m, lw=2.4, ms=7, label=lab[k])
ax.axhline(0, color=INK, lw=1)
ax.fill_between(range(1, 7), 0, 6.5, color=CORAL, alpha=0.06)
ax.text(1.05, 6.1, "short: more people needed at level 3+ than recorded evidence supplies", fontsize=10, color=CORAL)
ax.text(1.05, -5.6, "covered", fontsize=10, color=TEAL)
ax.set_xticks(range(1, 7)); ax.set_xticklabels(Q[1:], fontsize=11); ax.set_ylim(-6, 6.6)
ax.set_ylabel("people short (+) or spare (−) at level 3+", fontsize=11.5)
ax.set_title("Figure 31.9 — Skills-gap forecast without new hiring or training (synthetic)", fontsize=13.5, fontweight="bold", loc="left")
ax.legend(loc="lower right", fontsize=10.5, frameon=False, ncol=2)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig31_9_skills_gap")

# Figure 31.10 adverse-decision boundary ------------------------------------------
fig, ax = plt.subplots(figsize=(12, 8.6)); ax.set_xlim(0, 12); ax.set_ylim(0, 8.6); ax.axis("off")
ax.text(6, 8.3, "Figure 31.10 — The adverse-decision boundary: four layers in code", ha="center", fontsize=13.5, fontweight="bold")
ax.text(2.2, 7.7, "PLANNING PLANE (roles only)", ha="center", fontsize=10.5, color=TEAL, fontweight="bold")
ax.text(9.6, 7.7, "DECISION PLANE (accountable people)", ha="center", fontsize=10.5, color=CORAL, fontweight="bold")
box(ax, 0.3, 6.5, 3.8, 0.95, "Scenario agent (read-only identity)\nscope: planning; cannot be granted\nselect, decide, approve or dispatch", fc="#e3f1f2", ec=TEAL, size=9.5, hatch="//")
box(ax, 0.3, 5.1, 3.8, 1.0, "1  Tool registry\nplanning tools return RoleCount only;\nperson fields refused at registration", size=9.5)
box(ax, 0.3, 3.7, 3.8, 1.0, "Fan · Monte Carlo · Markov · allocation\ncounts by site, role and quarter", size=9.5)
box(ax, 0.3, 2.3, 3.8, 1.0, "2  Output screen\nIDs (both forms), roster names,\nrestricted fields → route to a person", size=9.5)
box(ax, 0.3, 0.9, 3.8, 0.95, "Draft memo to Helen's team\n(a proposal; signed by people)", fc="#e3f1f2", ec=TEAL, size=9.5)
for y1, y2 in ((6.5, 6.1), (5.1, 4.7), (3.7, 3.3), (2.3, 1.85)): arrow(ax, (2.2, y1), (2.2, y2), TEAL)
ax.add_patch(Rectangle((5.0, 0.6), 0.25, 7.2, fc=CORAL, ec=CORAL, alpha=0.85))
ax.text(5.125, 4.2, "no person data crosses left;  no decision crosses right", rotation=90, ha="center", va="center", fontsize=9.5, color="white", fontweight="bold")
box(ax, 6.1, 6.5, 5.6, 0.95, "Executive chooses a case · representatives consulted\npool and criteria agreed · eight checks SC-1 to SC-8", fc="#fbe3dc", ec=CORAL, size=9.5)
box(ax, 6.1, 5.1, 5.6, 1.0, "3  decide(): human principal on the named panel only;\nmethod usable (no FAIL, WARN justified, impact table read);\nrationale the employee will see", size=9.5)
box(ax, 6.1, 3.7, 5.6, 1.0, "Signed approvals bound to the decision's SHA-256:\npanel chair · HR director · employment counsel\n(three different people)", size=9.5)
box(ax, 6.1, 2.3, 5.6, 1.0, "4  Dispatcher (own service credential)\nrefuses: wrong token, missing or stale approval,\ndate before the legal floor, no appeal route", fc="#fbe3dc", ec=CORAL, size=9.5, bold=False)
box(ax, 6.1, 0.9, 5.6, 0.95, "Notice to the employee · appeal manager · audit log", size=9.5)
for y1, y2 in ((6.5, 6.1), (5.1, 4.7), (3.7, 3.3), (2.3, 1.85)): arrow(ax, (8.9, y1), (8.9, y2), CORAL)
arrow(ax, (4.1, 6.95), (6.1, 6.95), INK, ls="--"); ax.text(4.55, 7.55, "", fontsize=1); ax.text(4.5, 6.85, "case\nchoice\n(roles)", fontsize=8, ha="center", va="top")
save(fig, "fig31_10_adverse_decision_boundary")
print("ok")
