"""Learning that transfers: practice curves, evidence levels and a purpose guard (synthetic)."""
import math
import numpy as np

def simulate_practice(people, reps, t1, b, sd, p0, p_inf, k, seed):
    """Marked practice log: seconds per practice decision and whether it was marked correct.

    Time follows Wright's law t_n = t1 * n**-b with lognormal noise; the chance of a
    correct decision rises from p0 towards p_inf at rate k per rep. Synthetic only.
    """
    rng = np.random.default_rng(seed)
    n = np.arange(1, reps + 1)
    person = rng.lognormal(0, 0.25, people)[:, None]          # people differ in speed
    t = t1 * person * n ** -b * rng.lognormal(0, sd, (people, reps))
    p = p_inf - (p_inf - p0) * np.exp(-k * (n - 1))
    ok = rng.random((people, reps)) < p
    return t, ok

def fit_wright(t):
    """OLS of log median time on log rep: returns t1, b and the learning rate 2**-b."""
    med = np.median(t, axis=0)
    x = np.log(np.arange(1, len(med) + 1)); y = np.log(med)
    b1, b0 = np.polyfit(x, y, 1)
    return {"t1": float(np.exp(b0)), "b": float(-b1), "rate_per_doubling": float(2 ** b1)}

def reps_to_target(t1, b, target):
    return math.ceil((t1 / target) ** (1 / b))

def wilson(k, n, z=1.96):
    """Wilson score interval for k successes in n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)

def evidence_level(rec):
    """Highest level of evidence a person has for one skill.

    demonstrated needs an observed, marked run (9 of the last 10 correct) on the real task;
    completion and inference never count as readiness on their own.
    """
    if rec.get("in_work_months", 0) >= 6 and rec.get("observed"):
        return "in work"
    last = rec.get("marked", [])[-10:]
    if rec.get("observed") and len(last) == 10 and sum(last) >= 9:
        return "demonstrated"
    if rec.get("inferred"):
        return "inferred"
    if rec.get("completed"):
        return "completed"
    return "none"

ALLOWED = {"offer development", "schedule practice", "programme evaluation (aggregate)",
           "employee self-view", "readiness for an opted-in panel"}
REFUSED = {"redundancy selection", "performance rating", "pay decision", "disciplinary case",
           "ranking people", "exit list"}

def use_allowed(purpose, opted_in=False):
    """Purpose guard on learning and practice records."""
    if purpose in REFUSED:
        return False, "learning records may not be used for " + purpose
    if purpose == "readiness for an opted-in panel" and not opted_in:
        return False, "person has not opted in"
    if purpose not in ALLOWED:
        return False, "purpose not on the allowed list: " + purpose
    return True, ""

KIRKPATRICK = [
    ("1 Reaction", "end-of-session survey", "how the learning felt; not evidence of capability"),
    ("2 Learning", "20 marked practice refusals, observed", "can decide a flagged proposal in practice"),
    ("3 Behaviour", "trail: flagged proposals decided one by one with an adequate reason, by region", "does it at work"),
    ("4 Results", "approvals despite a failed check; corrections; incidents, by region", "what changed for crews"),
]
