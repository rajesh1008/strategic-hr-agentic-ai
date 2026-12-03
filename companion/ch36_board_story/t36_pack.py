"""The board pack as a computed artefact: every number bound to the record it came from (synthetic)."""
import hashlib


def record_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def bind(numbers, records, weights):
    """Place each number on a page by its ledger weight and bind it to its record's hash."""
    rows = []
    for nid, label, status, rid, owner in numbers:
        w = weights.get(status, 0.0)
        rows.append({"id": nid, "label": label, "status": status, "record": rid, "owner": owner,
                     "page": 2 if w == 1.0 else 3, "weight": w, "sha": record_hash(records[rid])})
    return rows


def pack_problems(pack, records_now, pages, required):
    """Checks run on the morning of the meeting; any problem stops the pack, it is not footnoted."""
    probs = [f"P1 missing page: {p}" for p in required if p not in pages]
    for r in pack:
        if r["page"] == 2 and r["status"] != "measured":
            probs.append(f"P2 {r['id']} on page 2 with status {r['status']}")
        if r["page"] == 3 and not r["owner"]:
            probs.append(f"P3 {r['id']} on page 3 has no owner for its promotion test")
        if record_hash(records_now[r["record"]]) != r["sha"]:
            probs.append(f"P4 {r['id']} record {r['record']} changed after the pack was frozen")
    scope = pages.get("named_human_scope", "")
    if "systems" not in scope:
        probs.append("P5 named-human count printed without its scope line")
    return probs


def regrades(old, new):
    """Numbers that moved page between two packs, with the status change that moved them."""
    before = {r["id"]: r for r in old}
    return [(r["id"], before[r["id"]]["status"], r["status"], before[r["id"]]["page"], r["page"])
            for r in new if r["id"] in before and before[r["id"]]["page"] != r["page"]]
