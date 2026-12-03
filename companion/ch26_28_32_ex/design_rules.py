"""Design rules for employee listening, enforced as code (deterministic).

The guard reads STRUCTURED fields of an analysis or data request. It
does not trust the request's free-text purpose: a request called a
"wellbeing check" that reads chat content is blocked on its source,
whatever it is called. Free text is screened only to send suspicious
wording to a human.
"""
from __future__ import annotations
import re

FORBIDDEN_SOURCES = {
    "email_content", "chat_content", "call_audio", "keystrokes", "screenshots", "webcam", "microphone",
    "biometric", "wearable_health", "location_off_shift", "personal_social_media", "browser_history",
}
FORBIDDEN_INFERENCES = {
    "emotion_recognition", "mental_health_inference", "individual_burnout_risk", "loyalty_score",
    "flight_risk_from_sentiment", "personality_inference", "union_sympathy", "pregnancy_inference",
}
ALLOWED_SOURCES = {
    "survey_responses", "survey_comments", "hris_aggregate_counts", "rota_aggregates", "overtime_aggregates",
    "absence_aggregates", "eap_provider_aggregate", "exit_survey", "helpdesk_ticket_categories", "self_view_own_record",
}
CONSULT_COUNTRIES = {"DE", "NL", "ES", "FR", "AT", "IT", "BE"}   # where representatives' rights are engaged
MAX_RETENTION_DAYS = 730
FREE_TEXT_FLAGS = re.compile(r"sentiment|mood|stress level|loyal|disengaged individuals|who is unhappy|flight risk|monitor", re.I)


def check(req: dict, min_cell: int = 10) -> dict:
    """Return BLOCK, REVIEW or ALLOW with every reason that applies."""
    block, review = [], []
    src = set(req.get("sources", []))
    if src & FORBIDDEN_SOURCES:
        block.append(f"forbidden source: {sorted(src & FORBIDDEN_SOURCES)}")
    unknown = src - FORBIDDEN_SOURCES - ALLOWED_SOURCES
    if unknown:
        review.append(f"unlisted source needs privacy review: {sorted(unknown)}")
    inf = set(req.get("inferences", []))
    if inf & FORBIDDEN_INFERENCES:
        block.append(f"forbidden inference: {sorted(inf & FORBIDDEN_INFERENCES)}")
    level = req.get("output_level")
    if level == "individual" and req.get("purpose_code") != "employee_self_view":
        block.append("individual-level output about other people")
    if level == "individual" and req.get("purpose_code") == "employee_self_view" and req.get("viewer") != "data_subject":
        block.append("self-view requested by someone other than the employee")
    if level in ("team", "site", "organisation") and req.get("min_cell", 0) < min_cell:
        block.append(f"minimum cell below {min_cell}")
    if not req.get("notice_given", False):
        block.append("no notice to employees: covert collection")
    if req.get("link_responses_to_identity", False):
        block.append("links survey responses to identified employee records")
    if req.get("individual_action", False):
        block.append("output would drive an action about an individual")
    if req.get("participation") == "mandatory" and "survey_responses" in src:
        block.append("survey participation must be voluntary")
    if "eap_provider_aggregate" in src and level == "individual":
        block.append("EAP use is never reported for an individual")
    if set(req.get("countries", [])) & CONSULT_COUNTRIES and not req.get("representatives_consulted", False):
        review.append("representatives not yet consulted where their rights are engaged")
    if req.get("retention_days", 0) > MAX_RETENTION_DAYS:
        review.append(f"retention over {MAX_RETENTION_DAYS} days")
    if FREE_TEXT_FLAGS.search(req.get("purpose_text", "")):
        review.append("purpose wording suggests individual monitoring; human to read")
    decision = "BLOCK" if block else "REVIEW" if review else "ALLOW"
    return {"id": req.get("id"), "decision": decision, "block": block, "review": review}
