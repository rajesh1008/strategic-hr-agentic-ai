"""Appeal outcomes as evaluation metrics (synthetic reconsideration requests on the hire path)."""
import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def metrics(appeals: dict) -> dict:
    out = {}
    for g, (dec, req, up) in appeals.items():
        out[g] = {"request_rate": req / dec, "uphold_share": up / req if req else 0.0,
                  "upheld_per_1000": 1000 * up / dec, "uphold_ci": wilson(up, req),
                  "upheld_rate_ci": wilson(up, dec)}
    return out


def outliers(appeals: dict) -> list:
    """A group is flagged when its upheld-per-decision lower bound sits above everyone else's pooled upper bound."""
    flags = []
    for g, (dec, req, up) in appeals.items():
        rest = [v for k, v in appeals.items() if k != g]
        d2, u2 = sum(v[0] for v in rest), sum(v[2] for v in rest)
        if wilson(up, dec)[0] > wilson(u2, d2)[1]:
            flags.append(g)
    return flags


def capture(appeals: dict, audit: dict) -> dict:
    """Appeals only see errors someone challenged. An independent audit sample estimates the error rate,
    so the share of errors that ever become an upheld appeal can be estimated (roughly)."""
    dec = sum(v[0] for v in appeals.values())
    up = sum(v[2] for v in appeals.values())
    err = audit["errors"] / audit["sampled"]
    lo, hi = wilson(audit["errors"], audit["sampled"])
    caught = (up / dec) / err if err else float("nan")
    return {"error_rate": err, "error_ci": (lo, hi), "errors_estimated": err * dec, "upheld": up,
            "share_caught": caught, "share_caught_range": ((up / dec) / hi, (up / dec) / lo if lo else float("inf"))}


def evaluation_rule(m: dict, flags: list, max_uphold_lower: float = 0.10) -> list:
    """Appeals feed the evaluation: a breach sends the use to its owner for review, never to an automatic change."""
    out = [f"AP-1 {g}: upheld share lower bound {v['uphold_ci'][0]:.1%} above {max_uphold_lower:.0%}"
           for g, v in m.items() if v["uphold_ci"][0] > max_uphold_lower]
    out += [f"AP-2 {g}: upheld per decision above every other region's range" for g in flags]
    return out
