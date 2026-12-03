"""Tests for R66 Privacy-Preserving Aggregate Reporting Guard."""

import pytest
from privacy_release_guard import AggregateReleaseGuard, PrivacyBlock


def _cohort(prefix: str, n: int, pos: int) -> list[tuple[str, int]]:
    return [(f"{prefix}-{i}", 1 if i < pos else 0) for i in range(n)]


def test_complementary_suppression_prevents_total_subtraction():
    guard = AggregateReleaseGuard(min_cell=10)
    groups = {
        "dept_a": _cohort("a", 30, 15),
        "dept_b": _cohort("b", 25, 12),
        "dept_c": _cohort("c", 14, 3),  # primary suppressed (pos=3 < 10)
    }
    res = guard.publish_partition_table("analyst-1", "rel-1", groups)
    assert res["status"] == "PUBLISHED_AGGREGATE_ONLY"
    assert res["primary_suppressed"] == ["dept_c"]
    # Complementary suppression hides next-smallest group (dept_b) so dept_c cannot be subtracted from total
    assert res["complementary_suppressed"] == ["dept_b"]
    assert res["groups"]["dept_b"]["suppressed"] == "complementary"
    assert res["groups"]["dept_a"]["suppressed"] is None
    assert res["differential_privacy_claimed"] is False


def test_cross_release_differencing_attack_blocked():
    """Directly defeats the R57 1-person cross-release differencing disclosure."""
    guard = AggregateReleaseGuard(min_cell=10)
    base = _cohort("u", 40, 20)
    r1 = guard.publish_partition_table("analyst-1", "q1", {"all": base})
    assert r1["status"] == "PUBLISHED_AGGREGATE_ONLY"

    # Add 1 single new person -> symmetric difference is 1 (< 10) -> BLOCKED!
    plus_one = base + [("u-new-1", 1)]
    r2 = guard.publish_partition_table("analyst-1", "q2", {"all": plus_one})
    assert r2["status"] == "BLOCKED_CROSS_RELEASE_DIFFERENCING"
    assert r2["symmetric_difference_size"] == 1


def test_query_budget_enforced():
    guard = AggregateReleaseGuard(min_cell=10, max_queries_per_analyst=2)
    c1 = _cohort("x", 30, 15)
    assert guard.publish_partition_table("a1", "r1", {"g": c1})["remaining_query_budget"] == 1
    assert guard.publish_partition_table("a1", "r2", {"g": c1})["remaining_query_budget"] == 0
    with pytest.raises(PrivacyBlock, match="budget exhausted"):
        guard.publish_partition_table("a1", "r3", {"g": c1})
