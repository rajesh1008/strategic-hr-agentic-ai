"""R66 Privacy-Preserving Aggregate Reporting Guard (Req 8.7 / 2.7).

Extends R57 static minimum-cell suppression with:
  1. Primary small-cell suppression (numerator < k OR complement n - count < k OR n < k).
  2. Complementary suppression across partitioned groups so a single suppressed cell
     cannot be reconstructed from the grand total.
  3. Release-history cross-release differencing guard: blocks any subsequent query whose
     cohort symmetric difference |A Δ B| against a prior released cohort satisfies
     0 < |A Δ B| < k (defeating the exact R57 cross-release differencing disclosure!).
  4. Per-analyst query budget limiting repeated overlapping probes.

HONEST LIMIT: Deterministic query-history suppression is NOT formal (ε, δ)-differential
privacy; `differential_privacy_claimed` is explicitly False, and the R57 static-only
failure remains preserved in `test_lab.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class PrivacyBlock(ValueError):
    pass


@dataclass
class AggregateReleaseGuard:
    min_cell: int = 10
    max_queries_per_analyst: int = 5
    release_history: list[dict[str, Any]] = field(default_factory=list)
    analyst_query_counts: dict[str, int] = field(default_factory=dict)

    def publish_partition_table(
        self,
        analyst_id: str,
        release_id: str,
        groups: dict[str, list[tuple[str, int]]],
    ) -> dict[str, Any]:
        """Publish an aggregate rate table across disjoint groups with primary +
        complementary suppression and cross-release differencing protection."""
        used = self.analyst_query_counts.get(analyst_id, 0)
        if used >= self.max_queries_per_analyst:
            raise PrivacyBlock("analyst query budget exhausted")

        all_ids = frozenset(uid for rows in groups.values() for uid, _ in rows)
        # Check cross-release differencing against EVERY previously released cohort
        for prev in self.release_history:
            prev_ids = prev["cohort_ids"]
            sym_diff = len(all_ids ^ prev_ids)
            if 0 < sym_diff < self.min_cell:
                return {
                    "release_id": release_id,
                    "status": "BLOCKED_CROSS_RELEASE_DIFFERENCING",
                    "conflicting_prior_release": prev["release_id"],
                    "symmetric_difference_size": sym_diff,
                    "min_cell": self.min_cell,
                    "differential_privacy_claimed": False,
                }

        # Step 1: Primary suppression check per group
        cells = {}
        primary_suppressed = []
        for gname, rows in sorted(groups.items()):
            n = len(rows)
            pos = sum(1 for _, y in rows if y == 1)
            comp = n - pos
            if n < self.min_cell or pos < self.min_cell or comp < self.min_cell:
                cells[gname] = {"n": None, "positives": None, "rate": None, "suppressed": "primary"}
                primary_suppressed.append(gname)
            else:
                cells[gname] = {"n": n, "positives": pos, "rate": round(pos / n, 4), "suppressed": None}

        # Step 2: Complementary suppression if EXACTLY ONE group was suppressed (prevents subtraction from total!)
        complementary_suppressed = []
        if len(primary_suppressed) == 1 and len(groups) >= 2:
            # Suppress the next smallest non-suppressed cell as complementary protection
            unsup = [
                (len(groups[g]), g)
                for g in groups
                if g not in primary_suppressed
            ]
            unsup.sort()
            victim = unsup[0][1]
            cells[victim] = {"n": None, "positives": None, "rate": None, "suppressed": "complementary"}
            complementary_suppressed.append(victim)

        total_n = len(all_ids)
        total_pos = sum(y for rows in groups.values() for _, y in rows)
        total_ok = total_n >= self.min_cell and total_pos >= self.min_cell and (total_n - total_pos) >= self.min_cell

        self.analyst_query_counts[analyst_id] = used + 1
        self.release_history.append({"release_id": release_id, "cohort_ids": all_ids})

        return {
            "release_id": release_id,
            "status": "PUBLISHED_AGGREGATE_ONLY",
            "groups": cells,
            "total": {
                "n": total_n if total_ok else None,
                "positives": total_pos if total_ok else None,
            },
            "primary_suppressed": primary_suppressed,
            "complementary_suppressed": complementary_suppressed,
            "remaining_query_budget": self.max_queries_per_analyst - self.analyst_query_counts[analyst_id],
            "differential_privacy_claimed": False,
        }
