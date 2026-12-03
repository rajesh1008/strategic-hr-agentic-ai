"""What a zero is worth, and when a count is a signal (synthetic series; exact binomial and Poisson)."""
import math


def zero_upper_bound(n: int, conf: float = 0.95) -> float:
    """Exact one-sided upper bound on a rate after 0 events in n trials: 1 - (1 - conf) ** (1 / n)."""
    return 1 - (1 - conf) ** (1 / n)


def trials_to_rule_out(rate: float, conf: float = 0.95) -> int:
    """Smallest n with 0 events that puts the upper bound below `rate`."""
    return math.ceil(math.log(1 - conf) / math.log(1 - rate))


def coverage(in_scope: float, out_of_scope: float) -> float:
    """Share of consequential decisions the count can see; a zero says nothing about the rest."""
    return in_scope / (in_scope + out_of_scope)


def u_chart(counts, exposure, per=10000):
    """Centre line and three-sigma limits per quarter, as events per `per` actions."""
    u = sum(counts) / sum(exposure)
    out = []
    for c, n in zip(counts, exposure):
        sd = math.sqrt(u / n)
        lo, hi = max(0.0, u - 3 * sd), u + 3 * sd
        out.append({"rate": c / n * per, "centre": u * per, "lcl": lo * per, "ucl": hi * per,
                    "signal": not (lo <= c / n <= hi)})
    return out


def poisson_tail(k: int, mean: float) -> float:
    """P(X >= k) for a Poisson count with the given mean."""
    return 1 - sum(math.exp(-mean) * mean ** i / math.factorial(i) for i in range(k))


def leave_one_out(counts, exposure, i):
    """Is quarter i unusual against the rate of the other quarters? Exact Poisson tail."""
    rate = (sum(counts) - counts[i]) / (sum(exposure) - exposure[i])
    return poisson_tail(counts[i], rate * exposure[i])
