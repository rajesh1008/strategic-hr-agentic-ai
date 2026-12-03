"""Flagship 1 (annual compensation cycle) diagrams. Source of record; renders SVG and 1800-px-wide PNG."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
TEAL, CORAL, SAND, INK, GREY = "#1f6f78", "#d9644a", "#f3e6c8", "#1d1d1d", "#8a8a8a"
def box(ax, x, y, w, h, text, fc="white", ec=INK, size=11, bold=False, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.6, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, wrap=True,
            fontweight="bold" if bold else "normal")
def arrow(ax, a, b, text="", color=INK, ls="-", size=9.5, off=(0, 0.12)):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=1.5, color=color, ls=ls))
    if text: ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, ha="center", va="bottom", fontsize=size, color=color)
def save(fig, name):
    fig.savefig(name + ".svg"); fig.savefig(name + ".png", dpi=150); plt.close(fig)

# 1 Architecture
fig, ax = plt.subplots(figsize=(12, 8)); ax.set_xlim(0, 12); ax.set_ylim(0, 8); ax.axis("off")
ax.text(6, 7.7, "Flagship 1 — compensation cycle: who may read, calculate, approve and write", ha="center", fontsize=14, fontweight="bold")
ax.text(1.9, 7.3, "READ-ONLY AGENTS (propose, explain)", ha="center", fontsize=10, color=TEAL, fontweight="bold")
for i, t in enumerate(["Matching assistant\n(propose_match)", "Statement drafter\n(cover note only)", "Committee-pack\nsummariser", "Employee Q&A\n(from the record)"]):
    box(ax, 0.3, 5.9 - i * 1.25, 3.2, 0.95, t, fc="#e3f1f2", ec=TEAL)
ax.text(5.9, 7.3, "DETERMINISTIC SERVICES (code + tests)", ha="center", fontsize=10, color=INK, fontweight="bold")
for i, t in enumerate(["Market pricing: age, interpolate,\nblend, geo factor, ranges", "Merit + incentive engine:\nguidelines, proration, pool, cents",
                       "Checks: compression, equity,\nArt. 9 indicators, Art. 10 trigger", "Benefits + pension rules:\neligibility, limits, provider recon"]):
    box(ax, 4.3, 5.9 - i * 1.25, 3.4, 0.95, t, fc=SAND)
ax.text(10.1, 7.3, "PEOPLE AND THE WRITE PATH", ha="center", fontsize=10, color=CORAL, fontweight="bold")
box(ax, 8.5, 5.9, 3.2, 0.95, "Analysts, managers,\ncalibration panel", ec=CORAL)
box(ax, 8.5, 4.65, 3.2, 0.95, "Approval service\n(signed, versioned)", ec=CORAL, bold=True)
box(ax, 8.5, 3.4, 3.2, 0.95, "Dispatcher (separately\nauthenticated; sole writer)", fc="#fbe3dc", ec=CORAL, bold=True)
box(ax, 8.5, 2.15, 3.2, 0.95, "HRIS · payroll · equity\nadmin · pension provider", ec=INK)
box(ax, 0.3, 0.35, 11.4, 0.95, "Evidence store: survey extracts, approved matches, rule versions, run outputs, signatures, readback reports (append-only)", fc="#f4f4f4", ec=GREY)
for i in range(4): arrow(ax, (4.3, 6.2 - i * 1.25), (3.5, 6.2 - i * 1.25), "", TEAL, "--")
ax.text(3.9, 6.55, "reads", ha="center", fontsize=8.5, color=TEAL)
arrow(ax, (8.5, 6.35), (7.7, 6.35), "", INK)
ax.text(8.1, 6.88, "requests\ncalculations", ha="center", fontsize=8.5)
arrow(ax, (10.1, 5.9), (10.1, 5.6), "", INK)
arrow(ax, (10.1, 4.65), (10.1, 4.35), "", CORAL)
arrow(ax, (10.1, 3.4), (10.1, 3.1), "", CORAL)
arrow(ax, (8.5, 2.6), (7.7, 2.6), "", INK)
ax.text(8.1, 3.12, "readback", ha="center", fontsize=8.5)
ax.text(1.9, 1.55, "No write scopes. No approvals.\nOutputs are drafts checked by people.", ha="center", fontsize=9.5, color=TEAL)
ax.text(6, 1.55, "Inputs and outputs are logged with rule versions.", ha="center", fontsize=9.5)
save(fig, "fig29_7_flagship1_architecture")

# 2 Sequence (merit + incentive batch)
lanes = ["Manager", "Merit engine", "Calibration\npanel", "Approval\nservice", "Dispatcher", "Payroll /\nHRIS", "Recon"]
fig, ax = plt.subplots(figsize=(12, 9)); ax.set_xlim(0, 12); ax.set_ylim(0, 9); ax.axis("off")
ax.text(6, 8.7, "Flagship 1 — one merit and incentive batch, in order", ha="center", fontsize=14, fontweight="bold")
xs = [0.9 + i * 1.7 for i in range(len(lanes))]
for x, l in zip(xs, lanes):
    box(ax, x - 0.75, 7.7, 1.5, 0.75, l, fc="#e3f1f2" if l.startswith("Merit") or l == "Recon" else "white", size=9.5)
    ax.plot([x, x], [0.3, 7.7], color=GREY, lw=1, ls=":")
steps = [(0, 1, "proposals (ratings, %)"), (1, 0, "guideline + budget check"), (1, 2, "flags: z-score, off-guide"),
         (2, 1, "panel changes (signed)"), (1, 3, "batch v3 + totals + hash"), (3, 4, "approved batch (2 signers)"),
         (4, 5, "write increases + awards"), (5, 6, "readback register"), (6, 3, "reconcile: mismatch blocks"),
         (3, 5, "release instruction (payroll lead)")]
y = 7.2
for a, b, t in steps:
    arrow(ax, (xs[a], y), (xs[b], y), t, CORAL if b in (4, 5) or a == 4 else INK, size=9, off=(0, 0.06)); y -= 0.68
ax.text(6, 0.05, "Every arrow is logged; a batch that fails reconciliation never reaches release.", ha="center", fontsize=9.5)
save(fig, "fig29_8_flagship1_sequence")

# 3 State machine
fig, ax = plt.subplots(figsize=(14, 7)); ax.set_xlim(0, 14); ax.set_ylim(0, 7); ax.axis("off")
ax.text(7, 6.6, "Flagship 1 — batch state machine (only listed transitions exist)", ha="center", fontsize=14, fontweight="bold")
W = 1.9
S = {"DRAFT": (0.3, 4.6), "CHECKED": (3.1, 4.6), "CALIBRATED": (5.9, 4.6), "APPROVED": (8.7, 4.6), "DISPATCHED": (11.5, 4.6),
     "READBACK_OK": (11.5, 1.9), "RELEASED": (8.7, 1.9), "BLOCKED": (5.9, 1.9), "WITHDRAWN": (0.3, 1.9)}
for k, (x, y) in S.items():
    box(ax, x, y, W, 0.85, k, fc="#fbe3dc" if k in ("BLOCKED", "WITHDRAWN") else ("#e3f1f2" if k in ("READBACK_OK", "RELEASED") else SAND), size=10.5, bold=True)
def c(k, dx=W / 2, dy=0.425): x, y = S[k]; return (x + dx, y + dy)
for a_, b_, t in [("DRAFT", "CHECKED", "engine:\nno errors"), ("CHECKED", "CALIBRATED", "panel\nsigns"),
                  ("CALIBRATED", "APPROVED", "2 approvers\nsign"), ("APPROVED", "DISPATCHED", "dispatcher\nwrites")]:
    arrow(ax, c(a_, W), c(b_, 0)); ax.text((c(a_, W)[0] + c(b_, 0)[0]) / 2, 5.15, t, ha="center", va="bottom", fontsize=9)
arrow(ax, c("DISPATCHED", W / 2, 0), c("READBACK_OK", W / 2, 0.85)); ax.text(12.55, 3.7, "reconciliation\nclean", fontsize=9, va="center")
arrow(ax, c("READBACK_OK", 0), c("RELEASED", W)); ax.text(11.0, 2.45, "payroll lead\nreleases", ha="center", va="bottom", fontsize=9)
arrow(ax, c("DISPATCHED", 0.3, 0), c("BLOCKED", W - 0.2, 0.85), "", CORAL); ax.text(9.9, 3.75, "reconciliation\nmismatch", ha="center", fontsize=9, color=CORAL)
arrow(ax, c("BLOCKED", 0.2, 0.85), c("DRAFT", W - 0.2, 0), "", CORAL); ax.text(3.9, 3.75, "corrected as a\nnew version", ha="center", fontsize=9, color=CORAL)
arrow(ax, c("DRAFT", W / 2, 0), c("WITHDRAWN", W / 2, 0.85), "", GREY); ax.text(1.4, 3.6, "owner withdraws", fontsize=9, color=GREY)
ax.text(7, 0.9, "Agents never move a batch. An edit after APPROVED creates a new DRAFT version; signatures do not carry over.", ha="center", fontsize=10.5)
save(fig, "fig29_9_flagship1_state_machine")
print("ok")
