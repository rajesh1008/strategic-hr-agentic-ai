"""Release manifest, environment isolation, promotion checks, drift and a sequential canary (synthetic)."""
import hashlib, json, math, random

RANK = {"dev": 0, "staging": 1, "shadow": 2, "prod": 3}


def digest(manifest: dict) -> str:
    """One hash for everything that defines a release: model id, prompt, tools, matrix, golden set, flags."""
    canon = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest()


def isolation_problems(envs: list) -> list:
    out, seen = [], {}
    for e in envs:
        if e["data"] == "live" and e["name"] not in ("shadow", "prod"):
            out.append(f"ISO-1 {e['name']}: live personal data below shadow")
        if e["secrets"] in seen:
            out.append(f"ISO-2 {e['name']}: shares secrets with {seen[e['secrets']]}")
        seen[e["secrets"]] = e["name"]
        for t in e["can_reach"]:
            base = t.replace("-read", "")
            if RANK[base] > RANK[e["name"]] and not t.endswith("-read"):
                out.append(f"ISO-3 {e['name']}: can write to {t}")
        if e["name"] == "shadow" and e["output_to"] != "reviewers":
            out.append("ISO-4 shadow: output reaches someone other than reviewers")
    return out


def promotion_problems(manifest: dict, records: list, owners: dict, agents: set, builders: set) -> list:
    """records: one per environment the release passed, in order."""
    out, d = [], digest(manifest)
    for r in records:
        if r["digest"] != d:
            out.append(f"PR-1 {r['env']}: artefact differs from the manifest (rebuilt, not promoted)")
        if not r["passed"]:
            out.append(f"PR-2 {r['env']}: evaluation not passed")
    prod = [r for r in records if r["env"] == "prod"]
    if prod:
        p = prod[0]
        if p.get("approver") != owners.get(manifest["service"]):
            out.append(f"PR-3 prod: approver {p.get('approver')!r} is not the named product owner")
        if p.get("approver") == p.get("submitter"):
            out.append("PR-4 prod: the submitter approved their own release")
        if p.get("dispatcher") in agents | builders or not p.get("dispatcher_separately_authenticated"):
            out.append("PR-5 prod: not dispatched by a separately authenticated dispatcher")
        if p.get("model_id") != manifest["model_id"]:
            out.append("PR-6 prod: running model differs from the pinned model")
    return out


def flatten(d: dict, pre: str = "") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{pre}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


def drift(desired: dict, observed: dict) -> list:
    a, b = flatten(desired), flatten(observed)
    return sorted((k, a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k))


# ---------- sequential probability ratio test on graded canary replies ----------
def sprt_bounds(alpha: float, beta: float) -> tuple:
    return math.log(beta / (1 - alpha)), math.log((1 - beta) / alpha)


def llr_step(x: int, p0: float, p1: float) -> float:
    return math.log(p1 / p0) if x else math.log((1 - p1) / (1 - p0))


def sprt(xs, p0, p1, alpha, beta, nmax=None):
    lo, hi = sprt_bounds(alpha, beta)
    s, n = 0.0, 0
    for x in xs:
        n += 1
        s += llr_step(x, p0, p1)
        if s >= hi:
            return "stop: propose rollback", n, s
        if s <= lo:
            return "pass: propose next stage", n, s
        if nmax and n >= nmax:
            break
    return "continue", n, s


def asn(p0, p1, alpha, beta) -> dict:
    """Wald's approximate expected sample size under p0 and under p1."""
    lo, hi = sprt_bounds(alpha, beta)
    ez = lambda p: p * math.log(p1 / p0) + (1 - p) * math.log((1 - p1) / (1 - p0))
    return {"p0": ((1 - alpha) * lo + alpha * hi) / ez(p0), "p1": (beta * lo + (1 - beta) * hi) / ez(p1)}


def binom_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    return min(1.0, sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, min(k, n) + 1)))


def fixed_n(p0, p1, alpha, beta, nmax=2000) -> tuple:
    """Smallest fixed sample n and cut-off c: fail the release if defects > c."""
    for n in range(1, nmax):
        for c in range(0, n):
            if 1 - binom_cdf(c, n, p0) <= alpha:
                if binom_cdf(c, n, p1) <= beta:
                    return n, c
                break
    return None


def simulate(p, p0, p1, alpha, beta, reps=4000, nmax=2000, seed=20261201) -> dict:
    rng = random.Random(seed)
    stops = ns = 0
    for _ in range(reps):
        res, n, _s = sprt((1 if rng.random() < p else 0 for _ in range(nmax)), p0, p1, alpha, beta, nmax)
        stops += res.startswith("stop")
        ns += n
    return {"p": p, "stop_share": stops / reps, "mean_n": ns / reps}


def exposure(daily: float, share: float, graded_per_day: float, n_needed: float, p: float) -> dict:
    """Replies served by the canary build, and expected defective ones, before a decision."""
    days = n_needed / min(graded_per_day, daily * share)
    served = days * daily * share
    return {"days": days, "served": served, "defective": served * p}
