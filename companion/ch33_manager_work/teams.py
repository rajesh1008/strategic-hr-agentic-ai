"""Human-agent team design: task decomposition and the HAT checks (synthetic)."""
import math

ACTORS = {"agent", "code", "human", "dispatcher"}

def sample_size(p_detect, confidence=0.95):
    """Zero-defect acceptance sample: smallest n with P(no defect seen | rate p) <= 1 - confidence."""
    if not 0 < p_detect < 1 or not 0 < confidence < 1:
        raise ValueError("p_detect and confidence must lie strictly between 0 and 1")
    return math.ceil(math.log(1 - confidence) / math.log(1 - p_detect))

def detectable(n, confidence=0.95):
    """Smallest defect rate a zero-defect sample of n detects with the given confidence."""
    if n <= 0:
        return 1.0
    return 1 - (1 - confidence) ** (1 / n)

def check_team(design, capacity_ok, sample_n, practice_per_month, bench, confidence=0.95, target=0.05,
               practice_floor=8, bench_min=2):
    """Run HAT-1 to HAT-8 on a team design. Returns {check: '' or finding}."""
    steps = {s["id"]: s for s in design}
    out = {}
    bad = [s["id"] for s in design if s.get("actor") not in ACTORS]
    if bad:
        raise ValueError("unknown actor in " + ", ".join(bad))
    agent_dec = [s["id"] for s in design if s["consequential"] and s["actor"] == "agent"]
    out["HAT-1"] = "" if not agent_dec else "consequential step held by an agent: " + ", ".join(agent_dec)
    agent_w = [s["id"] for s in design if s["actor"] == "agent" and s["writes"]]
    out["HAT-2"] = "" if not agent_w else "agent writes: " + ", ".join(agent_w)
    disp = [s for s in design if s["writes"]]
    miss = [s["id"] for s in disp if s["actor"] != "dispatcher" or steps.get(s.get("after", ""), {}).get("actor") != "human"]
    out["HAT-3"] = "" if disp and not miss else ("no dispatcher step" if not disp else "write not behind a human decision and a dispatcher: " + ", ".join(miss))
    out["HAT-4"] = "" if capacity_ok else "decision time not budgeted in the decider's week"
    deciders = {s["role"] for s in design if s["actor"] == "human" and s["consequential"] and s["what"].startswith("decide")}
    samplers = [s for s in design if s["actor"] == "human" and "sample" in s["what"]]
    if not samplers:
        out["HAT-5"] = "no independent sample"
    elif any(s["role"] in deciders for s in samplers):
        out["HAT-5"] = "sample read by the deciders themselves"
    elif detectable(sample_n, confidence) > target:
        out["HAT-5"] = f"sample of {sample_n} detects only {detectable(sample_n, confidence):.1%} at {confidence:.0%}"
    else:
        out["HAT-5"] = ""
    out["HAT-6"] = "" if practice_per_month >= practice_floor else f"{practice_per_month} evidenced decisions a month, floor {practice_floor}"
    thin = sorted(k for k, v in bench.items() if v < bench_min)
    out["HAT-7"] = "" if not thin else f"{len(thin)} site(s) below {bench_min} holders: " + ", ".join(thin)
    out["HAT-8"] = "" if any(s.get("stop") for s in design) else "no named stop route"
    return out

def review_hours(per_week, minutes):
    return per_week * minutes / 60
