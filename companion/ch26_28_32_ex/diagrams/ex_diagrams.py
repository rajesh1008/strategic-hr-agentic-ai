"""Flagship 5 (employee experience without surveillance) diagrams.
Source of record; renders SVG and 2400-px-wide PNG (200 dpi). Charts use
the SYNTHETIC outputs in ../outputs/ex_demo_output.json."""
import json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
TEAL, CORAL, SAND, INK, GREY, BLUE = "#1f6f78", "#d9644a", "#f3e6c8", "#1d1d1d", "#8a8a8a", "#3b5b92"
HERE = os.path.dirname(os.path.abspath(__file__))
O = json.load(open(os.path.join(HERE, "..", "outputs", "ex_demo_output.json")))

def box(ax, x, y, w, h, text, fc="white", ec=INK, size=11, bold=False, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.6, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, fontweight="bold" if bold else "normal")
def arrow(ax, a, b, text="", color=INK, ls="-", size=9.5, off=(0, 0.1)):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=1.5, color=color, ls=ls))
    if text: ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, ha="center", va="bottom", fontsize=size, color=color)
def save(fig, name):
    p = os.path.join(HERE, name); fig.savefig(p + ".svg"); fig.savefig(p + ".png", dpi=200); plt.close(fig)

# 1 Architecture ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 8.4)); ax.set_xlim(0, 12); ax.set_ylim(0, 8.4); ax.axis("off")
ax.text(6, 8.1, "Flagship 5 — listening without surveillance: who may propose, compute, approve and act", ha="center", fontsize=13.5, fontweight="bold")
ax.text(1.9, 7.6, "REASONING AGENTS (proposals only)", ha="center", fontsize=10, color=TEAL, fontweight="bold")
ax.text(6.0, 7.6, "DETERMINISTIC SERVICES (code + tests)", ha="center", fontsize=10, color=INK, fontweight="bold")
ax.text(10.1, 7.6, "PEOPLE AND THE ACTION PATH", ha="center", fontsize=10, color=CORAL, fontweight="bold")
for i, t in enumerate(["Listening designer\ndrafts plan + questions", "Theme assistant\nproposes codes for comments", "Action drafter\ndrafts team options\nfrom released aggregates"]):
    box(ax, 0.3, 6.3 - i * 1.55, 3.2, 1.2, t, fc="#e3f1f2", ec=TEAL, size=10)
svc = ["Survey validator\ntranslations, item rules", "Design-rules guard\nsources, inferences, notice", "Statistics\nreliability, weights, DiD", "Disclosure control\nmin cell 10, complements,\ndifferencing ledger"]
for i, t in enumerate(svc):
    box(ax, 4.4, 6.5 - i * 1.25, 3.2, 1.0, t, size=9.5)
ax.add_patch(Rectangle((4.25, 0.95), 3.5, 1.45, fill=False, ec=CORAL, lw=1.8, ls="--"))
box(ax, 4.4, 1.05, 3.2, 1.0, "Confidential survey processor\nresponses + tokens; no HR IDs", fc=SAND, size=9.5)
ax.text(6.0, 0.75, "aggregation boundary: nothing about fewer than 10 people leaves", ha="center", fontsize=8.5, color=CORAL)
ppl = ["Privacy officer", "Employee representatives\n(works council / union)", "Listening owner", "Team manager + team"]
for i, t in enumerate(ppl):
    box(ax, 8.5, 6.55 - i * 0.95, 3.2, 0.78, t, fc="#fbe3dc", ec=CORAL, size=9.5)
box(ax, 8.5, 2.35, 3.2, 0.8, "Approval service\nsigns: role, hash, version, expiry", size=9.2)
box(ax, 8.5, 1.15, 3.2, 0.9, "Dispatcher (own credential)\ninvite · close · publish", fc="#fbe3dc", ec=CORAL, size=9.5, bold=True)
arrow(ax, (3.5, 6.9), (4.4, 6.95), "", TEAL); arrow(ax, (3.5, 5.35), (4.4, 5.75), "", TEAL)
ax.text(3.95, 7.12, "submit", ha="center", fontsize=8.5, color=TEAL)
arrow(ax, (7.6, 5.75), (8.5, 6.75), "", INK); ax.text(7.75, 6.45, "decisions\n+ reasons", ha="left", fontsize=8.2)
arrow(ax, (7.6, 3.85), (8.5, 4.75), "", INK); ax.text(7.75, 4.55, "aggregates\nonly", ha="left", fontsize=8.2)
arrow(ax, (10.1, 3.65), (10.1, 3.15)); arrow(ax, (10.1, 2.35), (10.1, 2.05))
arrow(ax, (8.5, 1.6), (7.6, 1.6), "", CORAL); ax.text(8.05, 1.7, "only\nsigned\nactions", ha="center", fontsize=8, color=CORAL)
arrow(ax, (6.0, 2.4), (6.0, 2.75), "", INK)
ax.text(1.9, 1.75, "No write scopes. No approvals.\nNo access below the\naggregation boundary.", ha="center", fontsize=9.5, color=TEAL)
ax.text(6, 0.3, "Never connected: e-mail or chat content, call audio, keystrokes, screenshots, webcam, biometrics, wearables, off-shift location.", ha="center", fontsize=9.5, color=CORAL)
save(fig, "fig26_8_flagship5_architecture")

# 2 Sequence -------------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 9.4)); ax.set_xlim(0, 12); ax.set_ylim(0, 9.4); ax.axis("off")
ax.text(6, 9.1, "Flagship 5 — one listening cycle, in order", ha="center", fontsize=14, fontweight="bold")
lanes = ["Listening\nowner", "Designer\nagent", "Validator\n+ guard", "Privacy\nofficer", "Represent-\natives", "Approval\nservice", "Dispatcher", "Employees", "Processor +\ndisclosure"]
xs = [0.65 + i * 1.33 for i in range(len(lanes))]
for x, l in zip(xs, lanes):
    box(ax, x - 0.6, 8.15, 1.2, 0.65, l, size=8.5, fc="#e3f1f2" if "agent" in l else "#fbe3dc" if l.split("\n")[0] in ("Listening", "Privacy", "Represent-") else "white")
    ax.plot([x, x], [0.5, 8.15], color=GREY, lw=1, ls=":")
steps = [(0, 1, "brief"), (1, 2, "draft plan + items"), (2, 0, "errors / pass"), (0, 3, "review request"), (3, 5, "approve (role, hash)"),
         (0, 4, "consultation pack"), (4, 5, "agree / amend"), (0, 5, "approve opening"), (5, 6, "signed token"), (6, 7, "invitations (voluntary)"),
         (7, 8, "responses + comments"), (6, 8, "close on schedule"), (8, 8, "weights · suppression · audit"), (8, 0, "aggregates only"),
         (0, 5, "approve release"), (5, 6, "signed token"), (6, 7, "publish results to all staff")]
y = 7.75
for a, b, t in steps:
    col = CORAL if b == 6 or a == 6 else TEAL if 1 in (a, b) else INK
    if a == b:
        ax.add_patch(FancyArrowPatch((xs[a], y), (xs[a] - 0.01, y - 0.28), connectionstyle="arc3,rad=-1.6", arrowstyle="-|>", mutation_scale=12, lw=1.3, color=col))
        ax.text(xs[a] - 0.15, y - 0.12, t, ha="right", va="center", fontsize=8.5, color=col)
    else:
        arrow(ax, (xs[a], y), (xs[b], y), t, col, size=8.5, off=(0, 0.03))
    y -= 0.42
ax.text(6, 0.15, "Agents never sign or send. Edits after any approval send the cycle back to DRAFT.", ha="center", fontsize=10)
save(fig, "fig26_9_flagship5_sequence")

# 3 State machine --------------------------------------------------------
fig, ax = plt.subplots(figsize=(14, 7.4)); ax.set_xlim(0, 14); ax.set_ylim(0, 7.4); ax.axis("off")
ax.text(7, 7.05, "Flagship 5 — listening-cycle state machine (only listed transitions exist)", ha="center", fontsize=14, fontweight="bold")
W, H = 1.95, 0.8
top = ["DRAFT", "VALIDATED", "PRIVACY_APPROVED", "CONSULTED", "FIELDING", "CLOSED"]
bot = ["EVALUATED", "ACTIONS_AGREED", "RELEASED", "CHECKED", "ANALYSED"]
pos = {s: (0.25 + i * 2.28, 5.2) for i, s in enumerate(top)}
pos.update({s: (0.25 + (i + 1) * 2.28, 2.6) for i, s in enumerate(bot)})
pos["WITHDRAWN"] = (0.25, 0.6)
for s, (x, y_) in pos.items():
    box(ax, x, y_, W, H, s, fc="#fbe3dc" if s in ("WITHDRAWN",) else "#e3f1f2" if s in ("FIELDING", "RELEASED") else "white", size=9.5, bold=s in ("FIELDING", "RELEASED"))
def c(s, dx=0.0, dy=0.0): x, y_ = pos[s]; return (x + dx, y_ + dy)
lab = ["validator", "privacy officer", "reps (or DPO\nif not required)", "listening owner\n→ dispatcher", "schedule\n→ dispatcher"]
for i in range(len(top) - 1):
    arrow(ax, c(top[i], W, H / 2), c(top[i + 1], 0, H / 2)); ax.text((c(top[i], W)[0] + c(top[i + 1], 0)[0]) / 2, 6.05, lab[i], ha="center", va="bottom", fontsize=8.5)
arrow(ax, c("CLOSED", W / 2, 0), c("ANALYSED", W / 2, H)); ax.text(c("CLOSED", W / 2 + 0.1)[0], 4.3, "statistics", fontsize=8.5)
seq = ["ANALYSED", "CHECKED", "RELEASED", "ACTIONS_AGREED", "EVALUATED"]
lab2 = ["disclosure\ncontrol", "listening owner\n→ dispatcher", "managers\nwith teams", "DiD + checks"]
for i in range(len(seq) - 1):
    arrow(ax, c(seq[i], 0, H / 2), c(seq[i + 1], W, H / 2)); ax.text((c(seq[i], 0)[0] + c(seq[i + 1], W)[0]) / 2, 3.45, lab2[i], ha="center", va="bottom", fontsize=8.5)
arrow(ax, c("VALIDATED", 0.3, 0), c("DRAFT", W - 0.3, 0), "", CORAL, off=(0, -0.5))
ax.add_patch(FancyArrowPatch(c("CONSULTED", W / 2, 0), c("DRAFT", W / 2, 0), connectionstyle="arc3,rad=-0.25", arrowstyle="-|>", mutation_scale=14, lw=1.4, color=CORAL, ls="--"))
ax.text(8.0, 4.45, "any edit before fielding:\nback to DRAFT, approvals void", ha="left", fontsize=9, color=CORAL)
ax.text(2.6, 4.75, "fails checks", ha="center", fontsize=8.5, color=CORAL)
arrow(ax, c("DRAFT", W / 2, 0), c("WITHDRAWN", W / 2, H), "", GREY)
ax.text(1.35, 1.75, "owner or representatives\nwithdraw (any open state)", fontsize=8.5, color=GREY)
ax.text(8.2, 1.0, "Agents never move the cycle. Questionnaire frozen from FIELDING.\nRelease needs a disclosure pass and a signed, current approval.", ha="center", fontsize=10.5)
save(fig, "fig26_10_flagship5_state_machine")

# 4 Event study -----------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
for ax, key, title in [(axs[0], "did_parallel", "Parallel trends hold (by construction)"), (axs[1], "did_trend_break", "Adopters were already improving")]:
    ev = O[key]["event"]; ks = sorted(int(k) for k in ev) ; ks2 = sorted(ks + [-1])
    est = [0.0 if k == -1 else ev[str(k)][0] for k in ks2]; se = [0.0 if k == -1 else ev[str(k)][1] for k in ks2]
    ax.axhline(0, color=GREY, lw=1); ax.axvline(-0.5, color=GREY, lw=1, ls=":")
    ax.errorbar(ks2, est, yerr=[1.96 * s for s in se], fmt="o", color=TEAL if key == "did_parallel" else CORAL, capsize=4, lw=1.6)
    ax.plot([0, 3], [-0.25, -0.25], color=INK, lw=1, ls="--"); ax.text(1.5, -0.235, "planted effect, cohort A (−0.25)", ha="center", fontsize=8.5)
    ax.set_title(title, fontsize=11.5); ax.set_xlabel("quarters relative to adoption (−1 = base)")
    ax.text(-3.2, -0.36, f"pre-trend Wald p = {O[key]['pretrend_p']}\nplacebo = {O[key]['placebo']['placebo']} (se {O[key]['placebo']['se']})\n{O[key]['verdict'].split(':')[0]}", fontsize=8.5, va="top")
axs[0].set_ylabel("change in team demands score (lower = better)")
fig.suptitle("Figure data are SYNTHETIC: the method recovering an effect planted in the generator, not a measured benefit", fontsize=10.5, color=CORAL)
fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, "fig28_9_event_study_synthetic")

# 5 Non-response ---------------------------------------------------------
nrr = O["nonresponse"]
fig, axs = plt.subplots(1, 2, figsize=(12, 5.0), gridspec_kw={"width_ratios": [1.3, 1]})
labs = list(nrr["rates"]); vals = [nrr["rates"][k]["rate"] for k in labs]
axs[0].barh(range(len(labs)), vals, color=[CORAL if "frontline" in l else TEAL for l in labs])
axs[0].set_yticks(range(len(labs))); axs[0].set_yticklabels([l.replace("/", " · ") for l in labs], fontsize=9.5); axs[0].invert_yaxis()
for i, v in enumerate(vals): axs[0].text(v + 0.01, i, f"{v:.0%}", va="center", fontsize=9)
axs[0].set_xlim(0, 1); axs[0].set_title("Response rate by site and worker type", fontsize=11.5)
names = ["unweighted", "raked to HR\nmargins", "census truth\n(synthetic only)"]
v2 = [nrr["unweighted"], nrr["raked"], nrr["truth_synthetic_only"]]
axs[1].bar(range(3), v2, color=[GREY, TEAL, INK]); axs[1].set_xticks(range(3)); axs[1].set_xticklabels(names, fontsize=9)
lo, hi = nrr["sensitivity"][0]["implied_mean"], nrr["sensitivity"][-1]["implied_mean"]
axs[1].add_patch(Rectangle((0.6, lo), 0.8, hi - lo, fc=SAND, ec=CORAL, alpha=0.6)); axs[1].text(1.0, hi + 0.01, "sensitivity range\n(δ 0 to 0.5)", ha="center", fontsize=8.5, color=CORAL)
for i, v in enumerate(v2): axs[1].text(i, v - 0.07, f"{v:.2f}", ha="center", color="white", fontsize=10, fontweight="bold")
axs[1].set_ylim(2.8, 3.45); axs[1].set_title("Demands score (higher = worse)", fontsize=11.5)
fig.suptitle("SYNTHETIC: weighting moves the estimate towards the truth but cannot see strain that drives non-response", fontsize=10.5, color=CORAL)
fig.tight_layout(rect=(0, 0, 1, 0.93)); save(fig, "fig28_8_nonresponse_synthetic")

# 6 Qualitative audit ------------------------------------------------------
fig = plt.figure(figsize=(12, 8.2)); ax = fig.add_axes([0, 0.5, 1, 0.5]); ax.set_xlim(0, 12); ax.set_ylim(0, 4); ax.axis("off")
ax.text(6, 3.75, "Multilingual comments: model proposals are checked by people before anything is counted", ha="center", fontsize=13, fontweight="bold")
st = [("Comments\n(4 languages)", "white"), ("Redact names,\nphones, e-mails", "white"), ("Injection screen\n→ human", "#fbe3dc"),
      ("Proposed codes\n(model stand-in)", "#e3f1f2"), ("Two human coders\nper language", "#fbe3dc"), ("Adjudicate;\nkappa ≥ 0.70", "#fbe3dc"), ("Count distinct\nrespondents ≥ 10", "white")]
for i, (t, fc) in enumerate(st):
    box(ax, 0.2 + i * 1.69, 1.6, 1.5, 1.2, t, fc=fc, size=9)
    if i: arrow(ax, (0.2 + i * 1.69 - 0.19, 2.2), (0.2 + i * 1.69, 2.2))
ax.text(6, 0.9, "A language with no second qualified coder, or human kappa below 0.70, is held: its themes are not published.", ha="center", fontsize=10, color=CORAL)
ax.text(6, 0.45, "No verbatim quotes at team level; site-level quotes only with the writer's opt-in, after redaction and review.", ha="center", fontsize=10)
qa = O["qual"]["audit"]; langs = sorted(qa)
a1 = fig.add_axes([0.07, 0.08, 0.38, 0.36])
xx = range(len(langs)); a1.bar([i - 0.2 for i in xx], [qa[l]["kappa_humans"] for l in langs], 0.4, color=CORAL, label="human–human kappa")
a1.bar([i + 0.2 for i in xx], [qa[l]["proposal_coverage"] for l in langs], 0.4, color=TEAL, label="share with a proposal")
a1.axhline(0.70, color=INK, ls="--", lw=1); a1.text(3.45, 0.72, "kappa 0.70 gate", ha="right", fontsize=8.5); a1.set_xticks(list(xx)); a1.set_xticklabels(langs); a1.set_ylim(0, 1.05); a1.legend(fontsize=8.5, loc="lower left")
a1.set_title("Audit by language (synthetic)", fontsize=11)
a2 = fig.add_axes([0.56, 0.08, 0.4, 0.36])
th = ["workload", "rota", "support", "change", "tools", "pay"]
po = O["qual"]["themes_proposal_only"]["Campinas"]; au = {r["group"]: r for r in O["qual"]["themes_audited"]}["Campinas"]
a2.bar([i - 0.2 for i in range(6)], [po[t] for t in th], 0.4, color=TEAL, label="proposals counted unread")
a2.bar([i + 0.2 for i in range(6)], [au[t] if isinstance(au[t], int) else 0 for t in th], 0.4, color=INK, label="audited (0 = shown as <10)")
a2.set_xticks(range(6)); a2.set_xticklabels(th, fontsize=9); a2.legend(fontsize=8.5); a2.set_title("Campinas (Portuguese) theme counts", fontsize=11)
save(fig, "fig32_9_qual_audit_synthetic")
print("ok")
