"""Kaplan-Meier leaver curve for aggregate supply planning (see Chapter 28 for attrition models).

Planning use only: tenure-band leaver rates feed the Markov model. No person-level
score is produced or stored (Chapter 28, DR-28-01)."""
import numpy as np


def synthetic_spells(n=480, seed=20261201):
    """Back-office employment spells (quarters) with administrative censoring (synthetic).
    Early-tenure hazard higher; spells observed for at most 12 quarters."""
    rng = np.random.default_rng(seed)
    start = rng.integers(0, 12, n)                    # hire quarter within the 12-quarter window
    window = 12 - start                               # quarters observable before data cut
    t = np.empty(n, int)
    for i in range(n):
        q = 0
        while True:
            q += 1
            h = 0.06 if q <= 4 else 0.025             # true quarterly hazard by tenure
            if rng.random() < h or q >= 60:
                break
        t[i] = q
    observed = np.minimum(t, window)
    event = (t <= window).astype(int)
    return observed, event


def kaplan_meier(time, event):
    """Return [(t, at_risk, events, S(t))] at each distinct event time."""
    time = np.asarray(time); event = np.asarray(event)
    out, S = [], 1.0
    for u in np.unique(time[event == 1]):
        n = int((time >= u).sum()); d = int(((time == u) & (event == 1)).sum())
        S *= 1 - d / n
        out.append((int(u), n, d, S))
    return out


def naive_leaver_share(time, event, horizon):
    """The wrong estimate: leavers by horizon / everyone, ignoring censoring."""
    time = np.asarray(time); event = np.asarray(event)
    return float(((time <= horizon) & (event == 1)).mean())


def km_leaver_share(km, horizon):
    S = 1.0
    for t, _, _, s in km:
        if t <= horizon:
            S = s
    return 1 - S


def band_hazards(km, bands=((1, 4), (5, 12))):
    """Average quarterly hazard per tenure band from the KM curve: 1-(S_end/S_start)^(1/len)."""
    res = {}
    def S_at(x):
        S = 1.0
        for t, _, _, s in km:
            if t <= x:
                S = s
        return S
    for a, b in bands:
        s0, s1 = S_at(a - 1), S_at(b)
        res[f"q{a}-q{b}"] = 1 - (s1 / s0) ** (1 / (b - a + 1))
    return res


def annual_to_quarterly(p_year):
    """Constant-hazard conversion: q = 1 - (1 - p)^(1/4), not p/4."""
    return 1 - (1 - p_year) ** 0.25
