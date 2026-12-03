"""Minimum-cell rules, complementary suppression and a differencing guard."""
from __future__ import annotations
from collections import defaultdict
import numpy as np

MIN_CELL = 10      # agreed with employee representatives; never lowered by an agent


def aggregate(responses: list[dict], by: str, score, parent: str | None = None,
              min_cell: int = MIN_CELL) -> list[dict]:
    """Group means with primary and complementary suppression.

    Primary: any group with fewer than ``min_cell`` respondents.
    Complementary: within each parent (e.g. a site) the parent total is
    published, so the hidden groups taken together can be recovered by
    subtraction. If they number fewer than ``min_cell`` respondents,
    the smallest visible groups are hidden as well until they do not.
    Hidden groups whose pooled count reaches the minimum are released as
    one "other teams" row, so the people in them still have a voice.
    """
    groups = defaultdict(list)
    par = {}
    for r in responses:
        groups[r[by]].append(score(r))
        if parent:
            par[r[by]] = r[parent]
    rows = [{"group": g, "parent": par.get(g), "n": len(v), "mean": round(float(np.mean(v)), 2),
             "status": "shown", "_v": v} for g, v in sorted(groups.items())]
    for row in rows:
        if row["n"] < min_cell:
            row["status"] = "suppressed: below minimum"
    pooled = []
    if parent:
        for pv in sorted({r["parent"] for r in rows}):
            sib = [r for r in rows if r["parent"] == pv]
            hidden = [r for r in sib if r["status"] != "shown"]
            visible = sorted((r for r in sib if r["status"] == "shown"), key=lambda r: r["n"])
            while hidden and sum(r["n"] for r in hidden) < min_cell and visible:
                v = visible.pop(0); v["status"] = "suppressed: complementary"; hidden.append(v)
            hn = sum(r["n"] for r in hidden)
            if hidden and hn >= min_cell:
                vals = [x for r in hidden for x in r["_v"]]
                pooled.append({"group": f"other teams ({len(hidden)})", "parent": pv, "n": hn,
                               "mean": round(float(np.mean(vals)), 2), "status": "shown: pooled"})
    for row in rows:
        del row["_v"]
        if row["status"] != "shown":
            row["mean"] = None
            row["n"] = f"<{min_cell}" if row["n"] < min_cell else "hidden"
    return rows + pooled


class ReleaseLedger:
    """Refuses a cut whose population differs from an earlier released cut
    by fewer than ``min_cell`` people, which would let a reader subtract
    one table from another and isolate a small group.

    Respondent tokens stay inside the confidential processor; only the
    decision and reason are returned to the requester.
    """

    def __init__(self, min_cell: int = MIN_CELL):
        self.min_cell = min_cell
        self.released: list[tuple[str, frozenset]] = []

    def request(self, label: str, members: set) -> dict:
        m = frozenset(members)
        if len(m) < self.min_cell:
            return {"label": label, "decision": "refuse", "reason": "below minimum cell"}
        for prev_label, prev in self.released:
            diff = len(m ^ prev)
            if 0 < diff < self.min_cell:
                return {"label": label, "decision": "refuse",
                        "reason": f"differs from released cut '{prev_label}' by {diff} people"}
        self.released.append((label, m))
        return {"label": label, "decision": "release", "reason": "ok"}
