"""Ownership, evaluation, forum and separation load under three designs (synthetic)."""
import math
import t34_data as D


def variants(model: str, agents=None) -> dict:
    """Agent variants each region (or the centre) must own."""
    A = agents or D.AGENTS
    if model == "federated":
        out = {r: [] for r in D.REGIONS}
        for name, a in A.items():
            for r in a["used"]:
                out[r].append(name)
        return out
    return {"CENTRE": list(A)}


def owner_posts(model: str, agents=None, cap: int = 2) -> int:
    """Product owners needed when nobody owns more than `cap` variants (OM-8)."""
    return sum(math.ceil(len(v) / cap) for v in variants(model, agents).values() if v)


def monthly_hours(model: str, agents=None, p=None) -> dict:
    A = agents or D.AGENTS
    p = p or {}
    own_h = p.get("own_h", D.OWN_H)
    own = ev = 0.0
    for scope, names in variants(model, A).items():
        for n in names:
            m = A[n]["mode"]
            own += own_h[m]
            ev += D.EVAL_H / D.EVAL_EVERY[m]
    pairs = sum(len(a["used"]) for a in A.values())
    liaison = D.LIAISON_H * (pairs - len(A)) if model == "hybrid" else 0.0
    if model == "federated":
        forum = D.FORUM_H * (len(D.REGIONS) + 1)            # six regional forums and one to coordinate
    elif model == "hybrid":
        forum = D.FORUM_H + 2.0 * len(D.REGIONS)            # one forum; regional deciders attend their rows
    else:
        forum = D.FORUM_H
    return {"ownership": own, "evaluation": ev, "liaison": liaison, "forum": forum,
            "total": own + ev + liaison + forum}


def required_holders(model: str, region: str, agents=None) -> int:
    """Distinct eligible people a region must supply so that no separation rule is broken."""
    if model == "centralised":
        return 1                                            # a local appeal hearer
    if model == "hybrid":
        return 2                                            # local process owner and a different appeal hearer
    v = variants("federated", agents)[region]
    return math.ceil(len(v) / 2) + 3                        # owners, evaluator, process owner, appeal hearer


def separation_breaks(model: str, agents=None, regions=None) -> dict:
    R = regions or D.REGIONS
    out = {}
    for r, x in R.items():
        gap = required_holders(model, r, agents) - x["eligible"]
        if gap > 0:
            out[r] = gap
    return out
