"""Allocation of surplus roles to ring-fenced vacancies and training seats (counts, not people).

The optimiser answers: how many roles' worth of surplus in each role family can be matched to
each vacancy family, given training seats and adjacency? Which individuals apply, are
offered or accept is outside this module: employees opt in and accountable managers decide."""
import numpy as np
from scipy.optimize import linprog, milp, LinearConstraint, Bounds

from fan import glide
from fan import ATTRITION
# Stress test: the high case with attrition at half its planning rate and no ring-fenced
# redeployment assumed. What is left at the end of 2029 is the surplus that real vacancies
# and training seats must absorb.
STRESS_ATTRITION = {k: v * 0.5 for k, v in ATTRITION.items()}
SURPLUS = glide("high", attrition=STRESS_ATTRITION,
                redeploy={"hr_admin": 0, "payroll_admin": 0, "site_admin": 0})["at_risk_by_role"]
VACANCIES = {"platform_ops": 4, "service_centre": 4, "facilities_other_div": 5}
# training weeks needed to move from a role family to a vacancy family; None = not adjacent
ADJ = {
    ("hr_admin", "platform_ops"): 8, ("hr_admin", "service_centre"): 2, ("hr_admin", "facilities_other_div"): None,
    ("payroll_admin", "platform_ops"): 8, ("payroll_admin", "service_centre"): 2, ("payroll_admin", "facilities_other_div"): None,
    ("site_admin", "platform_ops"): 12, ("site_admin", "service_centre"): 4, ("site_admin", "facilities_other_div"): 1,
}
TRAINING_SEAT_WEEKS = 60       # seat-weeks available in 2029 (synthetic)
RISK_PENALTY = 1_000           # objective weight on a role left at risk
WEEK_COST = 1                  # objective weight per training week


def build(surplus=SURPLUS, vac=VACANCIES, adj=ADJ, seat_weeks=TRAINING_SEAT_WEEKS):
    R, V = list(surplus), list(vac)
    pairs = [(r, v) for r in R for v in V if adj[(r, v)] is not None]
    nx = len(pairs); nvar = nx + len(R)                    # x_rv, then at_risk_r
    c = np.array([WEEK_COST * adj[p] for p in pairs] + [RISK_PENALTY] * len(R), float)
    A, lb, ub, names = [], [], [], []
    for i, r in enumerate(R):                              # sum_v x_rv + risk_r = surplus_r
        row = np.zeros(nvar); row[[k for k, p in enumerate(pairs) if p[0] == r]] = 1; row[nx + i] = 1
        A.append(row); lb.append(surplus[r]); ub.append(surplus[r]); names.append(f"surplus[{r}]")
    for v in V:                                            # sum_r x_rv <= vacancies_v
        row = np.zeros(nvar); row[[k for k, p in enumerate(pairs) if p[1] == v]] = 1
        A.append(row); lb.append(0); ub.append(vac[v]); names.append(f"vacancies[{v}]")
    row = np.zeros(nvar); row[:nx] = [adj[p] for p in pairs]  # training seat-weeks
    A.append(row); lb.append(0); ub.append(seat_weeks); names.append("training_seat_weeks")
    return pairs, R, c, np.array(A), np.array(lb, float), np.array(ub, float), names


def solve(**kw):
    pairs, R, c, A, lb, ub, names = build(**kw)
    res = milp(c, constraints=LinearConstraint(A, lb, ub), integrality=np.ones(len(c)),
               bounds=Bounds(0, np.inf))
    if not res.success:
        raise RuntimeError(res.message)
    x = np.round(res.x).astype(int)
    alloc = {f"{r}->{v}": int(x[k]) for k, (r, v) in enumerate(pairs) if x[k]}
    at_risk = {r: int(x[len(pairs) + i]) for i, r in enumerate(R)}
    # LP relaxation for shadow prices (marginal value of one more unit of each constraint)
    A_ub = np.vstack([A[len(R):], -A[len(R):]]); b_ub = np.concatenate([ub[len(R):], -lb[len(R):]])
    lp = linprog(c, A_ub=A[len(R):], b_ub=ub[len(R):], A_eq=A[:len(R)], b_eq=lb[:len(R)],
                 bounds=[(0, None)] * len(c), method="highs")
    duals = {n: round(float(m), 2) for n, m in zip(names[len(R):], lp.ineqlin.marginals)}
    week_use = int(sum(x[k] * ADJ[p] for k, p in enumerate(pairs)))
    return {"allocation": alloc, "at_risk": at_risk, "seat_weeks_used": week_use,
            "objective": float(res.fun), "lp_objective": float(lp.fun), "shadow_prices": duals}
