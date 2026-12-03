"""Synthetic data for the employee-experience flagship (Larchmere Distribution).

Everything here is SYNTHETIC. Larchmere Distribution is invented for the
book's companion code; no number produced from it is a measurement of any
real organisation. The generator deliberately plants the problems the
chapter teaches: a weak item, a translation that shifts one item's meaning,
response that depends on the outcome, a small team, and a staggered
intervention.
"""
from __future__ import annotations
import numpy as np

SEED = 20261201
SITES = {            # site: (country, survey language, frontline share)
    "Tilbury": ("UK", "en", 0.70),
    "Duisburg": ("DE", "de", 0.65),
    "Zaragoza": ("ES", "es", 0.75),
    "Campinas": ("BR", "pt", 0.80),
}
DEMANDS_ITEMS = ["D1", "D2", "D3", "D4", "D5"]   # five-point agreement items
# D1-D3 measure the construct well; D4 is reverse-keyed; D5 is double-barrelled
LOADINGS = {"D1": 0.80, "D2": 0.75, "D3": 0.70, "D4": -0.65, "D5": 0.25}
GRADES = ["G1", "G2", "G3"]


def make_workforce(seed: int = SEED) -> list[dict]:
    """One row per employee: team, site, worker type and grade band only."""
    rng = np.random.default_rng(seed)
    rows, team_no = [], 0
    for site, (country, lang, front) in SITES.items():
        for _ in range(12):
            team_no += 1
            team = f"T{team_no:02d}"
            frontline = rng.random() < front
            size = int(rng.integers(14, 36)) if team_no != 7 else 9   # T07 is small
            for _ in range(size):
                rows.append({"team": team, "site": site, "country": country, "lang": lang,
                             "worker": "frontline" if frontline else "office",
                             "grade": GRADES[int(rng.choice(3, p=[0.55, 0.33, 0.12]))]})
    return rows


def _likert(x: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(3 + x), 1, 5).astype(int)


def make_survey(workforce: list[dict], seed: int = SEED, mnar: float = 0.6) -> dict:
    """Return the census truth and the responses actually received.

    Strain (the latent construct, higher = worse demands) is higher for
    frontline staff. The probability of responding falls with strain
    (``mnar``), so respondents look better than the workforce: the
    textbook case that weighting on known margins cannot fully repair.
    Portuguese D2 was translated so that it partly asks about pay, which
    lowers its loading in that language only.
    """
    rng = np.random.default_rng(seed + 1)
    n = len(workforce)
    front = np.array([w["worker"] == "frontline" for w in workforce])
    strain = rng.normal(0.0, 1.0, n) + 0.6 * front
    items = {}
    for it, lam in LOADINGS.items():
        lam_i = np.full(n, lam)
        if it == "D2":
            lam_i[np.array([w["lang"] == "pt" for w in workforce])] = 0.30
        noise = rng.normal(0, np.sqrt(max(1 - lam ** 2, 0.05)), n)
        items[it] = _likert(lam_i * strain + noise)
    base = np.where(front, 0.45, 0.75)
    p_resp = np.clip(base - mnar * 0.12 * strain, 0.05, 0.95)
    responded = rng.random(n) < p_resp
    resp = []
    for i, w in enumerate(workforce):
        if responded[i]:
            resp.append({**{k: w[k] for k in ("team", "site", "lang", "worker", "grade")},
                         "token": f"r{i:05d}", **{it: int(items[it][i]) for it in items},
                         "early": bool(rng.random() < 0.6)})
    truth = float(np.mean(_score_from(items)))
    return {"responses": resp, "truth_mean": truth, "n_workforce": n,
            "p_resp": p_resp, "strain": strain}


def _score_from(items: dict) -> np.ndarray:
    """Demands scale score from D1-D4 (D4 reversed; D5 dropped after review)."""
    return (items["D1"] + items["D2"] + items["D3"] + (6 - items["D4"])) / 4.0


def scale_score(r: dict) -> float:
    return (r["D1"] + r["D2"] + r["D3"] + (6 - r["D4"])) / 4.0


def make_panel(seed: int = SEED, periods: int = 8, parallel: bool = True) -> list[dict]:
    """Team-by-quarter aggregates of the demands score for a DiD example.

    Cohort A (12 teams) adopts rota redesign in period 3; cohort B
    (8 teams) in period 5; 28 teams never adopt in the window. The TRUE
    synthetic effect is -0.25 points for A and grows from -0.10 to -0.40
    for B. With ``parallel=False`` cohort A was chosen because its
    scores were already falling, which breaks parallel trends.
    Only aggregates (team mean and respondent count) leave this function.
    """
    rng = np.random.default_rng(seed + 2)
    rows = []
    teams = [f"T{i:02d}" for i in range(1, 49)]
    cohort = {t: ("A" if i < 12 else "B" if i < 20 else "never") for i, t in enumerate(teams)}
    for t in teams:
        alpha = rng.normal(3.0, 0.3)
        n_resp = int(rng.integers(10, 30))
        for q in range(periods):
            trend = 0.02 * q
            if not parallel and cohort[t] == "A":
                trend -= 0.06 * q
            eff = 0.0
            if cohort[t] == "A" and q >= 3:
                eff = -0.25
            if cohort[t] == "B" and q >= 5:
                eff = -0.10 - 0.15 * (q - 5)
            y = alpha + trend + eff + rng.normal(0, 0.08)
            rows.append({"team": t, "q": q, "cohort": cohort[t], "y": round(float(y), 4),
                         "n": n_resp, "true_effect": eff})
    return rows
