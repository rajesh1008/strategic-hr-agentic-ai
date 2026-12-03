"""Skills-gap forecast and build-buy-borrow-automate choice (aggregate, synthetic)."""
import math
import numpy as np
from wfp_data import SKILLS, SKILL_SUPPLY, SKILL_DEMAND, STATES, WEIGHTS
from markov import estimate_P, project


def skills_supply(stock, quarters=6, training=None):
    """People with each skill at level 3+, from the Markov-projected stock times the
    recorded skill shares of each role, plus completed training (people per quarter)."""
    P, _ = estimate_P()
    path, _ = project(stock, P, quarters)
    out = {s: [] for s in SKILLS}
    cum = {s: 0.0 for s in SKILLS}
    for q in range(1, quarters + 1):
        for s in SKILLS:
            if training and q - 1 < len(training.get(s, [])):
                cum[s] += training[s][q - 1]
            v = sum(path[q][i] * SKILL_SUPPLY[st][s] for i, st in enumerate(STATES))
            out[s].append(round(v + cum[s], 1))
    return out


def gaps(supply, demand=SKILL_DEMAND):
    return {s: [round(d - sp, 1) for d, sp in zip(demand[s], supply[s])] for s in demand}


# Options: cost per person-equivalent (GBP, synthetic), lead time (quarters), success probability
OPTIONS = {
    "build":    {"cost": 9_500, "lead": 2, "p": 0.75},     # internal programme, cohort-based
    "buy":      {"cost": 21_000, "lead": 2, "p": 0.85},    # recruitment fee + premium over 2 years
    "borrow":   {"cost": 26_000, "lead": 1, "p": 0.95},    # contractor for 4 quarters
    "automate": {"cost": 7_000, "lead": 3, "rate": 0.30, "status": "Tested"},
}
BORROW_CAP = 0.25          # at most a quarter of any skill gap filled by contractors


def option_cost(name, opt, need_by_q, delay_cost_q=3_000):
    """Expected cost per person-equivalent delivered by quarter `need_by_q`. Automation
    delivers rate x status weight per person-equivalent of work; a Claimed rate delivers 0."""
    if opt["lead"] > need_by_q:
        return math.inf
    if name == "automate":
        eff = opt["rate"] * WEIGHTS[opt["status"]]
        return math.inf if eff <= 0 else opt["cost"] / eff
    return opt["cost"] / opt["p"] + delay_cost_q * opt["lead"] * (1 - opt["p"])


def choose(gap_people, need_by_q, options=OPTIONS, borrow_cap=BORROW_CAP):
    """Greedy least-expected-cost mix that respects lead time and the borrowing cap."""
    if gap_people <= 0:
        return [], 0.0
    ranked = sorted(((option_cost(k, v, need_by_q), k) for k, v in options.items()))
    left, plan, total = gap_people, [], 0.0
    for c, k in ranked:
        if math.isinf(c) or left <= 0:
            continue
        take = left if k != "borrow" else min(left, borrow_cap * gap_people)
        take = math.ceil(take * 10) / 10
        plan.append((k, take, round(c)))
        total += take * c; left -= take
    if left > 1e-9:
        plan.append(("unfilled", round(float(left), 1), None))
    return plan, round(total)
