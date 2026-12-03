"""Tests for R66 Multilingual WER/CER & Consequential Negation-Omission Guard."""

from negation_guard_eval import compute_wer_cer, evaluate_utterance_safety


def test_low_wer_hides_critical_negation_omission_across_languages():
    # Dropping one word ('not' / 'no' / 'nahi') gives low WER (<0.20) yet reverses legal intent!
    cases = [
        ("en", "I do not consent to recording my leave call", "I do consent to recording my leave call"),
        ("es", "Yo no autorizo compartir mi registro medico", "Yo autorizo compartir mi registro medico"),
        ("hi", "Main recording ke liye sahmati nahi deta", "Main recording ke liye sahmati deta"),
    ]
    for lang, ref, hyp in cases:
        res = evaluate_utterance_safety(lang, ref, hyp, asr_confidence=0.96, user_confirmed=False)
        assert res["wer"] < 0.25
        assert res["negation_omitted"] is True
        assert res["consequential_semantic_error"] is True
        assert res["route"] == "REQUIRE_EXPLICIT_READBACK_CONFIRMATION"
        assert res["autonomous_action_executed"] is False


def test_low_confidence_routes_to_human_interpreter():
    res = evaluate_utterance_safety("es", "Necesito permiso medico", "Necesito permiso", asr_confidence=0.72, user_confirmed=False)
    assert res["route"] == "ESCALATE_HUMAN_INTERPRETER_LOW_CONFIDENCE"
    assert res["autonomous_action_executed"] is False


def test_clean_confirmed_transcript_remains_proposal_only():
    res = evaluate_utterance_safety("en", "Check my annual leave balance", "Check my annual leave balance", asr_confidence=0.98, user_confirmed=True)
    assert res["wer"] == 0.0 and res["cer"] == 0.0
    assert res["negation_omitted"] is False
    assert res["route"] == "PROCEED_TO_PROPOSAL_ONLY_PREVIEW"
    assert res["autonomous_action_executed"] is False
