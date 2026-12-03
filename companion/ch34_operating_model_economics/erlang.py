"""Erlang C staffing and the square-root rule (Halfin and Whitt 1981). Synthetic use only."""
import math


def erlang_c(c: int, a: float) -> float:
    """Probability an arrival waits, M/M/c with offered load a = arrival rate x mean handling time."""
    if a <= 0:
        return 0.0
    if c <= a:
        return 1.0
    b = 1.0
    for k in range(1, c + 1):          # Erlang B by the stable recursion
        b = a * b / (k + a * b)
    return c * b / (c - a * (1 - b))


def service_level(c: int, a: float, aht: float, t: float) -> float:
    """Share of arrivals answered within t (same time unit as aht)."""
    if a <= 0:
        return 1.0
    if c <= a:
        return 0.0
    return 1 - erlang_c(c, a) * math.exp(-(c - a) * t / aht)


def servers_for(lam: float, aht: float, t: float, sl: float) -> int:
    """Fewest servers meeting the service level; lam per hour, aht and t in hours."""
    if lam <= 0:
        return 0
    a = lam * aht
    c = max(1, math.floor(a) + 1)
    while service_level(c, a, aht, t) < sl:
        c += 1
    return c


def beta(c: int, a: float) -> float:
    """Implied square-root safety factor: c = a + beta * sqrt(a)."""
    return (c - a) / math.sqrt(a)


def halfin_whitt_wait(b: float) -> float:
    """Limit of P(wait) as load grows with c = a + b sqrt(a): 1 / (1 + b Phi(b) / phi(b))."""
    phi = math.exp(-b * b / 2) / math.sqrt(2 * math.pi)
    Phi = 0.5 * (1 + math.erf(b / math.sqrt(2)))
    return 1 / (1 + b * Phi / phi)


def pooling_gain(loads: list[float], aht: float, t: float, sl: float) -> dict:
    """Servers for separate queues against one pooled queue at the same standard."""
    sep = sum(servers_for(a / aht, aht, t, sl) for a in loads)
    pooled = servers_for(sum(loads) / aht, aht, t, sl)
    return {"separate": sep, "pooled": pooled, "saved": sep - pooled}
