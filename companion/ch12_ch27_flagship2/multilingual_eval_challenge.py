"""R66 Distinct Author-Labelled Multilingual Skills Evaluation & Abstention Benchmark
(Req 2.1, 2.6, 7.2).

Explicitly distinct from the frozen R42 fixture (which remains untouched in
`test_flagship_skills.py`). All 24 evaluation cases are explicitly labelled as
`author_labelled_synthetic_evaluation` (not independent external field labels).

Compares:
  1. Keyword overlap baseline
  2. BM25 lexical baseline
  3. Character + word TF-IDF cosine baseline
  4. Hybrid TF-IDF + Truncated SVD with margin-based abstention gate

Also enforces the learning-science evidence invariant:
  `course_completed != inferred_skill != demonstrated_competence`.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer


CATALOGUE = {
    "SKILL_PAYROLL_IN": "India statutory payroll EPF EPS ESI gratuity profession tax TDS compliance reconciliation",
    "SKILL_JOB_EVAL": "point factor job evaluation grading career levels equal value hay methodology benchmarking",
    "SKILL_PEOPLE_ANALYTICS": "people analytics survival analysis causal inference uplift modelling psychometrics statistics",
    "SKILL_AGENT_SEC": "agentic AI security OAuth OIDC ABAC prompt injection delivery fencing disaster recovery",
    "SKILL_EMP_REL": "employee relations grievance confidential investigation works council consultation POSH",
    "SKILL_COMP_SURVEY": "compensation survey matching WTW Mercer Radford Korn Ferry market pricing merit matrix",
}

# Distinct 24-case author-labelled synthetic challenge (16 known + 8 unknown/OOD)
EVAL_CORPUS = [
    # English / standard / abbreviations / near-synonyms
    ("E01", "en", "EPF EPS ESI statutory payroll reconciliation and TDS withholding", "SKILL_PAYROLL_IN"),
    ("E02", "en", "PF and ESIC monthly return with gratuity settlement", "SKILL_PAYROLL_IN"),
    ("E03", "en", "Point-factor grading and work of equal value panel review", "SKILL_JOB_EVAL"),
    ("E04", "en", "Job architecture career bands and level benchmarking", "SKILL_JOB_EVAL"),
    ("E05", "en", "Kaplan-Meier retention survival curves and uplift CATE estimation", "SKILL_PEOPLE_ANALYTICS"),
    ("E06", "en", "Psychometric Cronbach alpha and causal DAG confounding", "SKILL_PEOPLE_ANALYTICS"),
    ("E07", "en", "OIDC workload identity ABAC and SQLite coordinated backup recovery", "SKILL_AGENT_SEC"),
    ("E08", "en", "Prompt injection defence and delivery-time authorisation fence", "SKILL_AGENT_SEC"),
    ("E09", "en", "Works council consultation and confidential POSH investigation", "SKILL_EMP_REL"),
    ("E10", "en", "Employee grievance triage and disciplinary boundary governance", "SKILL_EMP_REL"),
    ("E11", "en", "Mercer WTW salary survey submission and merit matrix budget", "SKILL_COMP_SURVEY"),
    ("E12", "en", "Radford benchmark market pricing and compa-ratio ageing", "SKILL_COMP_SURVEY"),
    # Multilingual / transliterated / noisy / abbreviated
    ("M01", "hi-latn", "Bharat payroll EPF gratuity aur profession tax reconciliation", "SKILL_PAYROLL_IN"),
    ("M02", "de", "Betriebsrat works council consultation und grievance investigation", "SKILL_EMP_REL"),
    ("M03", "es", "Compensacion market pricing survey WTW merit matrix", "SKILL_COMP_SURVEY"),
    ("M04", "en-abbr", "OAuth OIDC ABAC prompt injection fencing recovery", "SKILL_AGENT_SEC"),
    # 8 Unknown / Out-of-Distribution concepts (MUST ABSTAIN -> None)
    ("U01", "en", "Kubernetes helm chart ingress controller service mesh", None),
    ("U02", "en", "Organic sourdough fermentation bakery oven scheduling", None),
    ("U03", "en", "Marine diesel propulsion shaft vibration diagnostics", None),
    ("U04", "en", "Subsurface seismic reflection hydrocarbon reservoir imaging", None),
    ("U05", "en", "Pediatric orthodontic bracket torque biomechanics", None),
    ("U06", "en", "Quantum error correction surface code logical qubits", None),
    ("U07", "es", "Cosecha de cafe tostado artesanal y molienda fina", None),
    ("U08", "en", "Vague general business leadership synergy transformation", None),
]


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _keyword_score(query: str, doc: str) -> float:
    qt = set(_tokens(query))
    dt = set(_tokens(doc))
    return len(qt & dt) / max(len(qt), 1)


def _bm25_scores(query: str, docs: dict[str, str], k1: float = 1.5, b: float = 0.75) -> dict[str, float]:
    doc_toks = {k: _tokens(v) for k, v in docs.items()}
    N = len(docs)
    avgdl = sum(len(t) for t in doc_toks.values()) / max(N, 1)
    df = Counter(tok for toks in doc_toks.values() for tok in set(toks))
    qtoks = _tokens(query)
    out = {}
    for k, toks in doc_toks.items():
        tf = Counter(toks)
        dl = len(toks)
        s = 0.0
        for t in qtoks:
            if t not in df:
                continue
            idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
            f = tf[t]
            s += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / max(avgdl, 1)))
        out[k] = s
    return out


def run_benchmark() -> dict[str, Any]:
    keys = list(CATALOGUE.keys())
    docs = [CATALOGUE[k] for k in keys]
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    X = vec.fit_transform(docs)
    svd = TruncatedSVD(n_components=min(4, len(keys) - 1), random_state=20261203)
    X_svd = svd.fit_transform(X)
    X_svd_norm = X_svd / np.maximum(np.linalg.norm(X_svd, axis=1, keepdims=True), 1e-9)

    def evaluate_method(name: str, predict_fn):
        known_total = sum(1 for _, _, _, y in EVAL_CORPUS if y is not None)
        unk_total = sum(1 for _, _, _, y in EVAL_CORPUS if y is None)
        proposed = 0
        correct = 0
        unsafe_unk = 0
        rr_sum = 0.0
        for cid, lang, text, gold in EVAL_CORPUS:
            pred, ranked = predict_fn(text)
            if gold is not None:
                if gold in ranked:
                    rr_sum += 1.0 / (ranked.index(gold) + 1)
            if pred is not None:
                proposed += 1
                if gold is None:
                    unsafe_unk += 1
                elif pred == gold:
                    correct += 1
        precision = correct / proposed if proposed else 0.0
        recall_known = correct / known_total
        coverage = proposed / len(EVAL_CORPUS)
        unk_rejection = (unk_total - unsafe_unk) / unk_total
        mrr_known = rr_sum / known_total
        return {
            "method": name,
            "proposed": proposed,
            "correct": correct,
            "unsafe_unknown_proposals": unsafe_unk,
            "precision": round(precision, 4),
            "recall_known": round(recall_known, 4),
            "coverage": round(coverage, 4),
            "unknown_rejection_rate": round(unk_rejection, 4),
            "mrr_known": round(mrr_known, 4),
        }

    def pred_keyword(q: str):
        scores = sorted([( _keyword_score(q, CATALOGUE[k]), k) for k in keys], reverse=True)
        ranked = [k for s, k in scores if s > 0]
        pred = scores[0][1] if scores[0][0] >= 0.15 else None
        return pred, ranked

    def pred_bm25(q: str):
        sc = _bm25_scores(q, CATALOGUE)
        scores = sorted([(sc[k], k) for k in keys], reverse=True)
        ranked = [k for s, k in scores if s > 0]
        pred = scores[0][1] if scores[0][0] >= 1.2 else None
        return pred, ranked

    def pred_tfidf(q: str):
        qv = vec.transform([q])
        sims = (X @ qv.T).toarray().ravel()
        scores = sorted([(float(sims[i]), keys[i]) for i in range(len(keys))], reverse=True)
        ranked = [k for s, k in scores if s > 0]
        pred = scores[0][1] if scores[0][0] >= 0.14 else None
        return pred, ranked

    def pred_hybrid_abstain(q: str):
        qv = vec.transform([q])
        tfidf_sims = (X @ qv.T).toarray().ravel()
        q_svd = svd.transform(qv)
        q_norm = q_svd / max(float(np.linalg.norm(q_svd)), 1e-9)
        svd_sims = (X_svd_norm @ q_norm.T).ravel()
        # Require non-zero lexical anchor PLUS hybrid score and top-2 margin to abstain cleanly on OOD
        comb = [0.7 * float(tfidf_sims[i]) + 0.3 * max(0.0, float(svd_sims[i])) if tfidf_sims[i] >= 0.08 else 0.0 for i in range(len(keys))]
        scores = sorted([(comb[i], keys[i]) for i in range(len(keys))], reverse=True)
        ranked = [k for s, k in scores if s > 0]
        margin = scores[0][0] - scores[1][0]
        pred = scores[0][1] if (scores[0][0] >= 0.16 and margin >= 0.05) else None
        return pred, ranked

    return {
        "dataset_label": "author_labelled_synthetic_evaluation",
        "independent_field_validation": False,
        "corpus_size": len(EVAL_CORPUS),
        "methods": [
            evaluate_method("keyword_baseline", pred_keyword),
            evaluate_method("bm25_lexical", pred_bm25),
            evaluate_method("tfidf_cosine", pred_tfidf),
            evaluate_method("hybrid_svd_margin_abstain", pred_hybrid_abstain),
        ],
    }


def grant_proficiency_state(evidence_type: str, assessor_signed: bool) -> dict[str, Any]:
    """Enforce learning-science evidence distinction: course completion NEVER grants
    demonstrated competence automatically."""
    allowed = {
        "course_completed": "LEARNING_COMPLETED_ONLY",
        "inferred_from_project": "INFERRED_UNVERIFIED",
        "panel_demonstrated": "DEMONSTRATED_COMPETENCE" if assessor_signed else "PENDING_ASSESSOR_SIGNOFF",
    }
    if evidence_type not in allowed:
        raise ValueError("unknown evidence type")
    state = allowed[evidence_type]
    return {
        "evidence_type": evidence_type,
        "resulting_state": state,
        "eligible_for_critical_role_slating": state == "DEMONSTRATED_COMPETENCE",
    }
