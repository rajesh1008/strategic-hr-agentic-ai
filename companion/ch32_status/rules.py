"""Effective-dated rule records for status, exemption and agency checks (Chapter 32).

Each record says what kind of authority it is (enacted law, guidance or this book's
hypothetical), when it applies, and which register entry it was read from. The engine
selects records by date; it never decides a person's status.
"""
from dataclasses import dataclass, field
from datetime import date

ENACTED, GUIDANCE, HYPOTHETICAL = "enacted", "guidance", "hypothetical"
# Where a commencement date was not read at source, a record starts on the date the
# text was read in force (READ). Earlier dates then have no record, and the engine
# says so instead of guessing.
READ = date(2026, 12, 1)
EU_MEMBERS = {"DE", "NL", "ES"}


@dataclass(frozen=True)
class Rule:
    rid: str                 # rule id used in packets and logs
    juris: str               # US, US-CA, UK, DE, IN, EU
    topic: str               # status, exemption, agency, consult
    kind: str                # enacted | guidance | hypothetical
    start: date
    end: date | None         # exclusive; None = open
    source: str              # research-register id
    params: dict = field(default_factory=dict, hash=False, compare=False)

    def live(self, on: date) -> bool:
        return self.start <= on and (self.end is None or on < self.end)


RULES = [
    # United States, FLSA employee or independent contractor (interpretive rules)
    Rule("US-FLSA-IC-2024", "US", "status", GUIDANCE, READ, date(2027, 1, 22), "R-638",
         {"test": "economic reality, six factors, totality",
          "factors": ["profit or loss from managerial skill", "investments", "permanence",
                      "nature and degree of control", "integral part of the business", "skill and initiative"]}),
    Rule("US-FLSA-IC-2027", "US", "status", GUIDANCE, date(2027, 1, 22), None, "R-639",
         {"test": "economic reality, two core factors weigh most; actual practice over contract",
          "core": ["nature and degree of control", "opportunity for profit or loss"],
          "other": ["skill required", "permanence", "integrated unit of production"]}),
    Rule("US-CA-ABC", "US-CA", "status", ENACTED, date(2020, 9, 4), None, "R-641",
         {"test": "employee unless the hiring entity shows A, B and C",
          "prongs": {"A": "free from control and direction, in contract and in fact",
                     "B": "work outside the usual course of the hiring entity's business",
                     "C": "customarily engaged in an independently established trade"}}),
    # FLSA salary level for the white-collar exemptions
    Rule("US-FLSA-SAL", "US", "exemption", ENACTED, READ, None, "R-640",
         {"weekly": 684.0}),
    # United Kingdom
    Rule("UK-ERA-230", "UK", "status", ENACTED, READ, None, "R-642",
         {"tiers": ["employee", "worker (limb b)", "self-employed"],
          "limb_b": "personal service for a party who is not a client or customer of the individual's business"}),
    Rule("UK-AWR-QP", "UK", "agency", ENACTED, date(2011, 10, 1), None, "R-268",
         {"weeks": 12, "any_break_max": 6, "sick_break_max": 28}),
    # Germany
    Rule("DE-BGB-611A", "DE", "status", ENACTED, READ, None, "R-645",
         {"test": "instruction-bound work in personal dependence; overall view; actual performance beats the label"}),
    Rule("DE-AUEG-MAX", "DE", "agency", ENACTED, READ, None, "R-643",
         {"months": 18, "gap_reset_months": 3}),
    Rule("DE-AUEG-EQPAY", "DE", "agency", ENACTED, READ, None, "R-643",
         {"months": 9}),
    Rule("DE-BETRVG-99", "DE", "agency", ENACTED, READ, None, "R-643",
         {"note": "council takes part under BetrVG s.99 before an agency worker is taken on (AUeG s.14(3))"}),
    Rule("DE-BETRVG-7", "DE", "agency", ENACTED, READ, None, "R-644",
         {"vote_after_months": 3}),
    # India (codes in force from 21 November 2025, R-110)
    Rule("IN-IRC-WORKER", "IN", "status", ENACTED, date(2025, 11, 21), None, "R-647",
         {"supervisory_wage_cap": 18000, "excluded": ["managerial", "administrative"]}),
    Rule("IN-OSH-CL", "IN", "agency", ENACTED, date(2025, 11, 21), None, "R-648",
         {"threshold": 50, "non_core": ["sanitation", "security", "canteen", "loading", "courier",
                                        "construction", "gardening", "housekeeping", "transport"]}),
    # European Union
    Rule("EU-PWD-PRESUMPTION", "EU", "status", ENACTED, date(2026, 12, 2), None, "R-646",
         {"scope": "digital labour platforms only; national transposition decides the facts"}),
    # This book's own rule (not law)
    Rule("BOOK-NO-MODEL-LABEL", "ALL", "status", HYPOTHETICAL, date(2026, 12, 1), None, "Chapter 32",
         {"rule": "no status, exemption or core-activity label may come from a model"}),
]


def applicable(juris: str, topic: str, on: date, rules=RULES) -> list[Rule]:
    """Records live on the date for the jurisdiction (and its parent) plus book-wide rules."""
    parents = {juris, juris.split("-")[0], "ALL"}
    if juris.split("-")[0] in EU_MEMBERS:
        parents.add("EU")
    return [r for r in rules if r.juris in parents and r.topic == topic and r.live(on)]


def check_register(rules=RULES) -> list[str]:
    """No overlapping records with the same id stem; every record cites a source and a kind."""
    out = []
    for r in rules:
        if r.kind not in (ENACTED, GUIDANCE, HYPOTHETICAL):
            out.append(f"{r.rid}: unknown kind {r.kind}")
        if not r.source:
            out.append(f"{r.rid}: no source")
        if r.end is not None and r.end <= r.start:
            out.append(f"{r.rid}: ends before it starts")
    stems = {}
    for r in rules:
        stem = r.rid.rsplit("-", 1)[0] if r.rid[-4:].isdigit() else r.rid
        stems.setdefault((r.juris, r.topic, stem), []).append(r)
    for k, rs in stems.items():
        rs = sorted(rs, key=lambda r: r.start)
        for a, b in zip(rs, rs[1:]):
            if a.end is None or a.end > b.start:
                out.append(f"{a.rid}/{b.rid}: overlapping effective dates")
    return out
