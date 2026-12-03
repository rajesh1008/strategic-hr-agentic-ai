"""Chapter 34 controls against selected NIST AI RMF 1.0 subcategories.

The subcategory wording was read in NIST AI 100-1 (January 2023) on 1 December 2026.
The mapping is this book's reading for a synthetic company. It is not a conformity
assessment, and mapping a control does not show that the control works.
"""
SUBCATS = {
    "GOVERN 1.6": "inventory of AI systems, resourced according to risk priorities",
    "GOVERN 1.7": "decommissioning and phasing out AI systems safely",
    "GOVERN 2.1": "roles, responsibilities and lines of communication documented and clear",
    "GOVERN 2.2": "personnel and partners receive AI risk management training",
    "GOVERN 2.3": "executive leadership takes responsibility for decisions about AI risks",
    "GOVERN 3.2": "roles and responsibilities for human-AI configurations and oversight defined",
    "GOVERN 4.3": "practices enable AI testing, identification of incidents and information sharing",
    "GOVERN 5.1": "feedback from those outside the team about impacts collected and integrated",
    "GOVERN 6.1": "policies address AI risks from third-party software, data and supply chain",
    "GOVERN 6.2": "contingency processes for failures or incidents in high-risk third-party AI",
    "MAP 3.5": "processes for human oversight defined, assessed and documented",
    "MEASURE 1.3": "internal experts who did not build the system, or independent assessors, assess it",
    "MEASURE 3.3": "feedback and appeal processes integrated into evaluation metrics",
    "MANAGE 2.4": "mechanisms and assigned responsibilities to supersede, disengage or deactivate",
    "MANAGE 3.1": "third-party AI risks and benefits monitored and controlled",
    "MANAGE 4.1": "post-deployment monitoring, including appeal, override, decommissioning, incident response and change management",
    "MANAGE 4.3": "incidents and errors communicated to relevant actors, including affected communities",
}

CONTROLS = {
    "OM-1 named employee as product owner":      ["GOVERN 2.1", "GOVERN 6.1"],
    "OM-2 owner is not the platform owner":      ["GOVERN 3.2"],
    "OM-3 Line owner and mode ceiling":          ["MAP 3.5"],
    "OM-4 two stop holders, two time zones":     ["MANAGE 2.4", "GOVERN 3.2"],
    "OM-5 independent evaluator and cadence":    ["MEASURE 1.3", "GOVERN 3.2", "MANAGE 4.1"],
    "OM-6 funded ownership hours":               ["GOVERN 1.6"],
    "OM-7 business partner's three rights":      ["MANAGE 2.4", "MAP 3.5"],
    "OM-8 two agents per owner at most":         ["GOVERN 1.6"],
    "Register of every agent, incl. vendor features": ["GOVERN 1.6", "GOVERN 6.1"],
    "FC-1 to FC-6 charter rows":                 ["GOVERN 2.1", "GOVERN 2.3"],
    "12-question charter test":                  ["GOVERN 2.1", "GOVERN 4.3"],
    "S1 to S4 separation rules":                 ["GOVERN 3.2", "MEASURE 1.3"],
    "Quarterly stop drill":                      ["MANAGE 2.4", "GOVERN 4.3"],
    "Stop right in supplier contracts":          ["GOVERN 6.1", "GOVERN 6.2", "MANAGE 3.1"],
    "Product owner named on releases":           ["MANAGE 3.1", "MANAGE 4.1"],
    "Gate refuses rows failing OM-1, OM-2, OM-4": ["MANAGE 2.4", "GOVERN 2.1"],
    "Skills shown by task (Table 34.2)":         ["GOVERN 2.2"],
    "Internal audit reruns the checks":          ["MEASURE 1.3", "GOVERN 4.3"],
    "Employee panel seat at the forum":          ["GOVERN 5.1"],
    "Process owner names the appeal route":      ["MEASURE 3.3", "MANAGE 4.1"],
    "Forum told of every decision (FC-4)":       ["MANAGE 4.3"],
}

PARTIAL = {   # mapped, but the chapter's control does not reach the whole subcategory
    "MEASURE 3.3": "appeal routes are named, but appeal outcomes are not yet an evaluation metric",
    "MANAGE 4.1": "no decommissioning step in the register or the charter",
    "MANAGE 4.3": "the forum is told; affected employees are not told of incidents by any charter row",
    "GOVERN 6.2": "a stop right exists; no tested contingency for a supplier-run agent failing",
}


def coverage() -> dict:
    out = {}
    for sc in SUBCATS:
        ctl = [c for c, scs in CONTROLS.items() if sc in scs]
        status = "gap" if not ctl else ("partial" if sc in PARTIAL else "mapped")
        out[sc] = {"status": status, "controls": ctl}
    return out


def check() -> list:
    """Problems with the crosswalk itself: unknown subcategories, unmapped controls, notes on unmapped rows."""
    probs = []
    for c, scs in CONTROLS.items():
        if not scs:
            probs.append(f"{c}: maps to nothing")
        for sc in scs:
            if sc not in SUBCATS:
                probs.append(f"{c}: unknown subcategory {sc}")
    for sc in PARTIAL:
        if sc not in SUBCATS:
            probs.append(f"partial note for unknown {sc}")
    return probs
