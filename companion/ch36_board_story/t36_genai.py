"""Chapter 36 controls against NIST AI 600-1 suggested actions (the book's mapping; not a conformity assessment)."""
import re
import unicodedata


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("\u2019", "'")
    return re.sub(r"\s+", " ", s)


def quotes_found(crosswalk, text):
    """Every quotation must occur in the saved NIST text, whitespace and ligatures normalised."""
    t = norm(text)
    return {a: norm(q) in t for a, q, *_ in crosswalk}


def tally(crosswalk):
    out = {"mapped": 0, "partial": 0, "gap": 0}
    for *_, status in crosswalk:
        out[status] += 1
    return out


def operating_evidence(crosswalk):
    """Actions supported by evidence from live operation; none in this book's synthetic record."""
    return [a for a, _, _, ev, _ in crosswalk if ev == "operating"]
