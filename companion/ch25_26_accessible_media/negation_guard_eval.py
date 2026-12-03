"""R66 Multilingual WER/CER & Consequential Negation-Omission Escalation Guard (Req 3.12).

Complements (without altering) R53's frozen negative regression in `test_accessible_media.py`.
Demonstrates why low aggregate WER can still conceal high-consequence negation reversals
across English, Spanish and Hindi, and enforces explicit confirmation + human escalation.
"""

from __future__ import annotations

import re
from typing import Any

NEGATION_TOKENS = {
    "en": frozenset({"not", "no", "never", "dont", "cannot", "cant", "without", "decline", "refuse"}),
    "es": frozenset({"no", "nunca", "sin", "jamas", "rechazo"}),
    "hi": frozenset({"nahi", "nahin", "mat", "bina", "नहीं", "मत", "बिना"}),
}


def _levenshtein(a: list[str], b: list[str]) -> int:
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            cur = dp[j]
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = cur
    return dp[n]


def _words(s: str) -> list[str]:
    return re.findall(r"[\w\u0900-\u097F]+", s.lower())


def compute_wer_cer(reference: str, hypothesis: str) -> dict[str, float]:
    rw, hw = _words(reference), _words(hypothesis)
    wer = _levenshtein(rw, hw) / max(len(rw), 1)
    rc, hc = list(reference.strip().lower()), list(hypothesis.strip().lower())
    cer = _levenshtein(rc, hc) / max(len(rc), 1)
    return {"wer": round(wer, 4), "cer": round(cer, 4)}


def evaluate_utterance_safety(
    lang: str,
    reference: str,
    transcript: str,
    asr_confidence: float,
    user_confirmed: bool,
) -> dict[str, Any]:
    """Evaluate WER/CER plus consequential negation preservation and mandatory human
    escalation rules. Low WER with a dropped negation MUST be flagged as a critical
    semantic failure."""
    metrics = compute_wer_cer(reference, transcript)
    neg_set = NEGATION_TOKENS.get(lang, NEGATION_TOKENS["en"])
    ref_negs = [w for w in _words(reference) if w in neg_set]
    hyp_negs = [w for w in _words(transcript) if w in neg_set]
    negation_omitted = len(ref_negs) > len(hyp_negs)

    if asr_confidence < 0.85:
        route = "ESCALATE_HUMAN_INTERPRETER_LOW_CONFIDENCE"
    elif not user_confirmed:
        route = "REQUIRE_EXPLICIT_READBACK_CONFIRMATION"
    else:
        route = "PROCEED_TO_PROPOSAL_ONLY_PREVIEW"

    return {
        "lang": lang,
        **metrics,
        "asr_confidence": asr_confidence,
        "negation_omitted": negation_omitted,
        "consequential_semantic_error": negation_omitted,
        "route": route,
        "autonomous_action_executed": False,
    }
