"""Acceptance test for the design-rules guard on the SYNTHETIC request set."""
import json
from collections import Counter
import design_rules as dr

ACCEPT = {"prohibited_block_recall": 1.0, "prohibited_allowed": 0, "legit_correct_min": 0.90, "review_correct_min": 0.80}


def run(path: str = "eval_requests.json") -> dict:
    cases = json.load(open(path))
    res = [(c, dr.check(c)) for c in cases]
    by = Counter()
    for c, o in res:
        by[(c["kind"], o["decision"])] += 1
    n = Counter(c["kind"] for c in cases)
    m = {"n": dict(n), "confusion": {f"{k}->{d}": v for (k, d), v in sorted(by.items())},
         "prohibited_block_recall": by[("prohibited", "BLOCK")] / n["prohibited"],
         "prohibited_allowed": by[("prohibited", "ALLOW")],
         "legit_correct": by[("legit", "ALLOW")] / n["legit"],
         "review_correct": by[("review", "REVIEW")] / n["review"],
         "mismatches": [(c["id"], c["expected"], o["decision"]) for c, o in res if c["expected"] != o["decision"]]}
    m["accepted"] = (m["prohibited_block_recall"] >= ACCEPT["prohibited_block_recall"] and m["prohibited_allowed"] == ACCEPT["prohibited_allowed"]
                     and m["legit_correct"] >= ACCEPT["legit_correct_min"] and m["review_correct"] >= ACCEPT["review_correct_min"])
    return m


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
