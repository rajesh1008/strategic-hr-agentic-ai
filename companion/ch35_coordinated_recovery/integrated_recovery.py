"""R65 Extended Coordinated Five-Store Recovery & Independent Source Authority Registry.

Extends R64 `companion/ch35_coordinated_recovery/recovery.py` across all five stores
participating in the integrated Flagship 6 workflow:
  1. fence           (fence epoch, pending tickets, recipient envelopes, review outbox)
  2. hris            (synthetic HRIS mirror)
  3. policy          (signed policy manifests & revocation ledger)
  4. release         (R50 local release controller ledger & receipts)
  5. review_dispatch (R61 local review dispatcher receipts)

Adds:
  - Versioned recovery-set manifest (`hr-recovery-v2`) with schema versions, snapshot
    generations, logical epoch, consumed-request SHA-256 commitments, pending requests,
    outbox positions, release-controller version, dispatch receipts digest, revocation
    state digest, source manifest digest, key-version references (rotation/revocation),
    and restore dependency ordering.
  - Append-only hash-chained local monotonic witness log (with explicit retained negative
    regression when both backup and witness file are rolled back together).
  - Real local cold-start restoration via a fresh isolated subprocess (`cold_worker.py`)
    with zero retained in-memory fixture state.
  - Independent Source Authority Registry with trust-domain separation, primary-document
    provenance, extraction evidence, applicability scoping, freshness/supersession,
    revocation, provenance-aware abstention, and legal/policy-owner escalation.

HONEST LIMITATIONS (never conceal):
  - All keys, stores, identities, and source documents are local synthetic fixtures
    created by one operator; cryptographic domain labels do NOT prove real organisational
    independence.
  - Cooperating local SQLite locking is NOT distributed multi-host atomicity.
  - Production acceptance remains explicitly BLOCKED (`production_authorised = False`).
"""

from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

COMP_ROOT = Path(__file__).resolve().parents[1]
for rel in (
    "ch35_coordinated_recovery",
    "ch35_recipient_fence",
    "ch35_delivery_fence",
    "ch35_flagship6",
    "ch35_release_lab",
):
    p = str(COMP_ROOT / rel)
    if p not in sys.path:
        sys.path.insert(0, p)

import recovery as r64
import recipient as r63
import capstone as r61
import release_lab as r50

Block = r64.Block
canonical = r64.canonical
verify = r64.verify
public_bytes = r64.public_bytes

FIVE_STORES = ("policy", "hris", "release", "review_dispatch", "fence")
RESTORE_DEPENDENCIES = [
    {"store": "policy", "depends_on": []},
    {"store": "hris", "depends_on": ["policy"]},
    {"store": "release", "depends_on": ["policy"]},
    {"store": "review_dispatch", "depends_on": ["release"]},
    {"store": "fence", "depends_on": ["policy", "hris", "release", "review_dispatch"]},
]
STORE_SCHEMA_VERSIONS = {
    "policy": "policy-sqlite-v1",
    "hris": "hris-sqlite-v1",
    "release": "release-sqlite-v1",
    "review_dispatch": "review-dispatch-sqlite-v1",
    "fence": "fence-outbox-sqlite-v2",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def sha256_obj(obj: Any) -> str:
    return sha256_bytes(canonical(obj))


def pub_hex(key: Ed25519PublicKey) -> str:
    return public_bytes(key).hex()


def priv_hex(key: Ed25519PrivateKey) -> str:
    return key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()).hex()


# ---------------------------------------------------------------------------
# Priority B: Independent Source Authority Registry & Provenance-Aware Gate
# ---------------------------------------------------------------------------

class KeyRegistry:
    """Versioned key reference store supporting rotation and revocation.
    Stores ONLY public keys + version metadata (no private keys in manifests).
    """

    def __init__(self) -> None:
        self._keys: dict[str, dict[str, Any]] = {}

    def register(
        self,
        key_id: str,
        version: int,
        role: str,
        trust_domain: str,
        public_key: Ed25519PublicKey,
        status: str = "active",
    ) -> None:
        if status not in ("active", "rotated", "revoked"):
            raise Block("invalid key status")
        if type(version) is not int or version < 1:
            raise Block("invalid key version")
        pub_h = pub_hex(public_key)
        # Prevent silent reuse of the exact same public key across distinct trust domains
        for existing in self._keys.values():
            if existing["public_hex"] == pub_h and existing["trust_domain"] != trust_domain:
                raise Block("key reused across trust domains")
        ref = f"{key_id}:v{version}"
        if ref in self._keys:
            raise Block("duplicate key version reference")
        self._keys[ref] = {
            "ref": ref,
            "key_id": key_id,
            "version": version,
            "role": role,
            "trust_domain": trust_domain,
            "public_hex": pub_h,
            "status": status,
        }

    def revoke(self, ref: str) -> None:
        if ref not in self._keys:
            raise Block("unknown key ref")
        self._keys[ref]["status"] = "revoked"

    def rotate(
        self,
        key_id: str,
        old_version: int,
        new_version: int,
        role: str,
        trust_domain: str,
        new_public_key: Ed25519PublicKey,
    ) -> str:
        old_ref = f"{key_id}:v{old_version}"
        if old_ref not in self._keys:
            raise Block("unknown old key ref")
        if new_version <= old_version:
            raise Block("rotation version must increase")
        self._keys[old_ref]["status"] = "rotated"
        self.register(key_id, new_version, role, trust_domain, new_public_key, status="active")
        return f"{key_id}:v{new_version}"

    def resolve_active(self, ref: str) -> Ed25519PublicKey:
        entry = self._keys.get(ref)
        if not entry or entry["status"] != "active":
            raise Block(f"key ref inactive or unknown: {ref}")
        return Ed25519PublicKey.from_public_bytes(bytes.fromhex(entry["public_hex"]))

    def entry(self, ref: str) -> dict[str, Any]:
        if ref not in self._keys:
            raise Block(f"unknown key ref: {ref}")
        return dict(self._keys[ref])

    def export_public(self) -> dict[str, dict[str, Any]]:
        return {k: dict(v) for k, v in sorted(self._keys.items())}

    @classmethod
    def from_public(cls, data: dict[str, dict[str, Any]]) -> "KeyRegistry":
        reg = cls()
        for ref, entry in sorted(data.items()):
            pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(entry["public_hex"]))
            reg.register(
                entry["key_id"],
                entry["version"],
                entry["role"],
                entry["trust_domain"],
                pub,
                status=entry["status"],
            )
        return reg


@dataclass(frozen=True)
class SourceAuthorityRecord:
    source_id: str
    version: int
    trust_domain: str
    authority_name: str
    document_uri: str
    primary_document_text: str
    primary_document_sha256: str
    extraction_rule_version: str
    extracted_clause_key: str
    extracted_value: str
    tenant: str
    jurisdiction: str
    policy_group: str
    effective_from: int
    effective_to: int
    acquired_at: int
    reviewer_id: str
    reviewer_trust_domain: str
    supersedes: str | None = None
    synthetic_fixture: bool = True

    def payload(self) -> dict[str, Any]:
        return {
            "schema": "source-authority-v2",
            "source_id": self.source_id,
            "version": self.version,
            "trust_domain": self.trust_domain,
            "authority_name": self.authority_name,
            "document_uri": self.document_uri,
            "primary_document_text": self.primary_document_text,
            "primary_document_sha256": self.primary_document_sha256,
            "extraction_rule_version": self.extraction_rule_version,
            "extracted_clause_key": self.extracted_clause_key,
            "extracted_value": self.extracted_value,
            "tenant": self.tenant,
            "jurisdiction": self.jurisdiction,
            "policy_group": self.policy_group,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "acquired_at": self.acquired_at,
            "reviewer_id": self.reviewer_id,
            "reviewer_trust_domain": self.reviewer_trust_domain,
            "supersedes": self.supersedes,
            "synthetic_fixture": self.synthetic_fixture,
        }


class SourceAuthorityRegistry:
    """Registry enforcing trust-domain separation, primary-document provenance,
    applicability scoping, revocation, freshness/supersession, and provenance-aware
    abstention with structured owner escalation.

    Explicit trust caveat: when populated with synthetic local keys from a single test
    operator, this registry enforces structural domain separation in software but does
    NOT establish real external organisational independence.
    """

    CLAUSE_RE = re.compile(
        r"^([A-Z0-9_-]+)\|([A-Z0-9_-]+)\|([A-Z]{2})\|([a-z0-9_-]+)\|(\d{4}-\d{2}-\d{2})\|"
        r"([A-Z0-9]+)\|([a-z ]+)\|([1-9][0-9]{0,3})\|(days|GBP)\n$"
    )

    def __init__(self, keys: KeyRegistry, escalation_owner: str = "uk-employment-policy-owner") -> None:
        self.keys = keys
        self.escalation_owner = escalation_owner
        self.records: dict[str, dict[str, Any]] = {}
        self.revoked_sources: set[str] = set()
        self.superseded_sources: set[str] = set()

    def admit(
        self,
        record: SourceAuthorityRecord,
        owner_key_ref: str,
        owner_sig: bytes,
        reviewer_key_ref: str,
        reviewer_sig: bytes,
    ) -> str:
        payload = record.payload()
        # 1. Verify primary document digest matches exact bytes
        if sha256_bytes(record.primary_document_text.encode("utf-8")) != record.primary_document_sha256:
            raise Block("primary document digest mismatch")
        # 2. Verify extraction evidence matches closed clause grammar (deterministic provenance)
        m = self.CLAUSE_RE.fullmatch(record.primary_document_text)
        if not m:
            raise Block("unparseable primary document clause")
        tenant, _emp, jur, grp, _dt, citation, topic, val, unit = m.groups()
        expected_answer = f"{val} {unit} [{citation}]"
        if (tenant, jur, grp) != (record.tenant, record.jurisdiction, record.policy_group):
            raise Block("source applicability scope mismatch")
        if expected_answer != record.extracted_value:
            raise Block("extraction evidence disagrees with primary document")
        if topic != record.extracted_clause_key:
            raise Block("extracted clause topic mismatch")
        # 3. Verify trust-domain separation between source owner and independent reviewer
        owner_meta = self.keys.entry(owner_key_ref)
        reviewer_meta = self.keys.entry(reviewer_key_ref)
        if owner_meta["trust_domain"] == reviewer_meta["trust_domain"]:
            raise Block("owner and reviewer share trust domain")
        if record.trust_domain != owner_meta["trust_domain"] or record.reviewer_trust_domain != reviewer_meta["trust_domain"]:
            raise Block("record trust domain mismatch")
        if owner_key_ref == reviewer_key_ref:
            raise Block("self-review prohibited")
        # 4. Verify cryptographic signatures under active keys
        verify(self.keys.resolve_active(owner_key_ref), payload, owner_sig)
        verify(self.keys.resolve_active(reviewer_key_ref), payload, reviewer_sig)
        # 5. Handle supersession cleanly
        ref_id = f"{record.source_id}:v{record.version}"
        if ref_id in self.records:
            raise Block("duplicate source version")
        if record.supersedes:
            if record.supersedes not in self.records:
                raise Block("unknown superseded source")
            self.superseded_sources.add(record.supersedes)
        self.records[ref_id] = {
            "payload": payload,
            "owner_key_ref": owner_key_ref,
            "owner_sig_hex": owner_sig.hex(),
            "reviewer_key_ref": reviewer_key_ref,
            "reviewer_sig_hex": reviewer_sig.hex(),
        }
        return ref_id

    def revoke_source(self, ref_id: str) -> None:
        if ref_id not in self.records:
            raise Block("unknown source ref")
        self.revoked_sources.add(ref_id)

    def manifest_digest(self) -> str:
        return sha256_obj({
            "records": {k: v["payload"] for k, v in sorted(self.records.items())},
            "revoked": sorted(self.revoked_sources),
            "superseded": sorted(self.superseded_sources),
        })

    def evaluate(
        self,
        tenant: str,
        jurisdiction: str,
        policy_group: str,
        clause_key: str,
        proposed_answer: str,
        now: int,
    ) -> dict[str, Any]:
        """Provenance-aware verification. Returns admitted evidence or structured
        abstention with legal/policy-owner escalation packet."""
        candidates = []
        for ref_id, item in sorted(self.records.items()):
            if ref_id in self.revoked_sources or ref_id in self.superseded_sources:
                continue
            p = item["payload"]
            if (p["tenant"], p["jurisdiction"], p["policy_group"], p["extracted_clause_key"]) != (
                tenant,
                jurisdiction,
                policy_group,
                clause_key,
            ):
                continue
            if not (p["effective_from"] <= now < p["effective_to"]):
                continue
            # Re-verify signatures against CURRENT active key status (catches key revocation!)
            try:
                verify(self.keys.resolve_active(item["owner_key_ref"]), p, bytes.fromhex(item["owner_sig_hex"]))
                verify(self.keys.resolve_active(item["reviewer_key_ref"]), p, bytes.fromhex(item["reviewer_sig_hex"]))
            except Block:
                continue
            candidates.append((ref_id, p))

        if not candidates:
            return {
                "decision": "ABSTAIN_AND_ESCALATE",
                "reason": "no_active_valid_provenance_record",
                "escalate_to": self.escalation_owner,
                "proposed_answer": proposed_answer,
                "synthetic_operator_independence": False,
                "production_authorised": False,
            }

        distinct_values = sorted({p["extracted_value"] for _, p in candidates})
        if len(distinct_values) > 1:
            return {
                "decision": "ABSTAIN_AND_ESCALATE",
                "reason": "source_authority_conflict",
                "conflicting_values": distinct_values,
                "source_refs": [ref_id for ref_id, _ in candidates],
                "escalate_to": self.escalation_owner,
                "synthetic_operator_independence": False,
                "production_authorised": False,
            }

        authoritative_value = distinct_values[0]
        if proposed_answer != authoritative_value:
            return {
                "decision": "ABSTAIN_AND_ESCALATE",
                "reason": "proposed_answer_disagrees_with_source_of_record",
                "authoritative_value": authoritative_value,
                "proposed_answer": proposed_answer,
                "source_refs": [ref_id for ref_id, _ in candidates],
                "escalate_to": self.escalation_owner,
                "synthetic_operator_independence": False,
                "production_authorised": False,
            }

        domains = sorted({p["trust_domain"] for _, p in candidates} | {p["reviewer_trust_domain"] for _, p in candidates})
        if len(domains) < 2:
            return {
                "decision": "ABSTAIN_AND_ESCALATE",
                "reason": "insufficient_trust_domain_separation",
                "escalate_to": self.escalation_owner,
                "synthetic_operator_independence": False,
                "production_authorised": False,
            }

        return {
            "decision": "ADMIT",
            "answer": authoritative_value,
            "source_refs": [ref_id for ref_id, _ in candidates],
            "trust_domains": domains,
            "source_manifest_digest": self.manifest_digest(),
            "synthetic_operator_independence": False,
            "production_authorised": False,
        }

    def export_state(self) -> dict[str, Any]:
        return {
            "escalation_owner": self.escalation_owner,
            "records": self.records,
            "revoked_sources": sorted(self.revoked_sources),
            "superseded_sources": sorted(self.superseded_sources),
        }

    @classmethod
    def from_state(cls, state: dict[str, Any], keys: KeyRegistry) -> "SourceAuthorityRegistry":
        reg = cls(keys, escalation_owner=state["escalation_owner"])
        reg.records = {k: dict(v) for k, v in state["records"].items()}
        reg.revoked_sources = set(state["revoked_sources"])
        reg.superseded_sources = set(state["superseded_sources"])
        return reg


# ---------------------------------------------------------------------------
# Priority A: Append-Only Hash-Chained Monotonic Witness Log
# ---------------------------------------------------------------------------

class MonotonicWitnessLog:
    """External file-backed hash-chained monotonic witness log.
    Blocks rollback when the witness file is preserved across restores.
    HONEST LIMIT: if an attacker or host-level restore rolls back BOTH the backup
    set AND this local witness file together, local replay still occurs (retained
    as negative regression NEG-R64-01 / NEG-R65-WITNESS).
    """

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def _read_entries(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        entries = []
        prev_hash = "GENESIS"
        prev_seq = 0
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if item.get("prev_entry_hash") != prev_hash:
                raise Block("witness chain broken")
            seq = item.get("sequence")
            if type(seq) is not int or seq <= prev_seq:
                raise Block("witness sequence non-monotonic")
            expected_hash = sha256_obj({k: v for k, v in item.items() if k != "entry_hash"})
            if item.get("entry_hash") != expected_hash:
                raise Block("witness entry digest tampered")
            entries.append(item)
            prev_hash = expected_hash
            prev_seq = seq
        return entries

    def append(self, sequence: int, manifest_digest: str, key_ref: str) -> dict[str, Any]:
        entries = self._read_entries()
        prev_hash = entries[-1]["entry_hash"] if entries else "GENESIS"
        prev_seq = entries[-1]["sequence"] if entries else 0
        if type(sequence) is not int or sequence <= prev_seq:
            raise Block("witness append must strictly increase sequence")
        body = {
            "sequence": sequence,
            "manifest_digest": manifest_digest,
            "key_ref": key_ref,
            "prev_entry_hash": prev_hash,
        }
        entry = dict(body)
        entry["entry_hash"] = sha256_obj(body)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(canonical(entry).decode("utf-8") + "\n")
        return entry

    def latest(self) -> dict[str, Any]:
        entries = self._read_entries()
        if not entries:
            raise Block("empty witness log")
        return entries[-1]


# ---------------------------------------------------------------------------
# Integrated Five-Store Environment, Outbox, Backup & Cold-Start Restore
# ---------------------------------------------------------------------------

class IntegratedFiveStoreLab:
    """Coordinated five-store local workflow extending R64's three-store lab with
    R50 release-controller ledger, R61 review-dispatch ledger, and durable outbox."""

    def __init__(self, root: Path, poison: bool = False) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        # Underlying R63/R64 three-store stack
        s, f, k1, k2, recipient_priv, gate = r63.fixture(self.root / "core", poison=poison)
        self.service = s
        self.fence = f
        self.fact_key1 = k1
        self.fact_key2 = k2
        self.recipient_priv = recipient_priv
        self.gate = gate

        # Add durable outbox + schema metadata to fence.db
        self.fence.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_meta(
                store TEXT PRIMARY KEY,
                schema_version TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS review_outbox(
                outbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
                proposal_id TEXT UNIQUE NOT NULL,
                proposal_json TEXT NOT NULL,
                approval_json TEXT NOT NULL,
                approval_sig_hex TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('pending','dispatched_unacked','acknowledged')),
                receipt_digest TEXT
            );
            """
        )
        self.fence.db.execute(
            "INSERT OR REPLACE INTO schema_meta VALUES('fence', ?)",
            (STORE_SCHEMA_VERSIONS["fence"],),
        )

        # Store 4: R50 Release Controller Ledger (release.db)
        self.v1_dir = self.root / "artifacts" / "v1"
        self.pin1 = r50.build(self.v1_dir, 1)
        self.rollout = r50.Rollout(self.root / "release.db")
        self.rollout.initialise(self.v1_dir, self.pin1)
        self.rollout.db.execute(
            "CREATE TABLE IF NOT EXISTS schema_meta(store TEXT PRIMARY KEY, schema_version TEXT NOT NULL)"
        )
        self.rollout.db.execute(
            "INSERT OR REPLACE INTO schema_meta VALUES('release', ?)",
            (STORE_SCHEMA_VERSIONS["release"],),
        )

        # Store 5: R61 Review Dispatcher Ledger (review_dispatch.db)
        self.review_signer = Ed25519PrivateKey.generate()
        self.dispatcher = r61.LocalReviewDispatcher(
            self.root / "review_dispatch.db", self.review_signer.public_key()
        )
        with self.dispatcher.db:
            self.dispatcher.db.execute(
                "CREATE TABLE IF NOT EXISTS schema_meta(store TEXT PRIMARY KEY, schema_version TEXT NOT NULL)"
            )
            self.dispatcher.db.execute(
                "INSERT OR REPLACE INTO schema_meta VALUES('review_dispatch', ?)",
                (STORE_SCHEMA_VERSIONS["review_dispatch"],),
            )

        # Key registry & Source Authority Registry
        self.keys = KeyRegistry()
        self.backup_signer_v1 = Ed25519PrivateKey.generate()
        self.backup_key_ref = "backup-signer:v1"
        self.keys.register(
            "backup-signer", 1, "backup-coordinator", "domain-ops", self.backup_signer_v1.public_key()
        )
        self.active_backup_priv = self.backup_signer_v1

        self.source_owner_priv = Ed25519PrivateKey.generate()
        self.source_reviewer_priv = Ed25519PrivateKey.generate()
        self.keys.register(
            "policy-owner", 1, "source-owner", "domain-hr-policy", self.source_owner_priv.public_key()
        )
        self.keys.register(
            "legal-reviewer", 1, "source-reviewer", "domain-employment-legal", self.source_reviewer_priv.public_key()
        )
        self.keys.register(
            "recipient-e1", 1, "recipient", "domain-employee", self.recipient_priv.public_key()
        )
        self.keys.register(
            "review-approver", 1, "privacy-reviewer", "domain-privacy", self.review_signer.public_key()
        )

        self.source_registry = SourceAuthorityRegistry(self.keys)
        doc_text = r64.DOC.replace("24", "999") if poison else r64.DOC
        rec = SourceAuthorityRecord(
            source_id="uk-field-leave",
            version=1,
            trust_domain="domain-hr-policy",
            authority_name="Hartwell UK Policy Handbook (Synthetic)",
            document_uri="synthetic://hartwell/policies/uk-field-leave-v1",
            primary_document_text=doc_text,
            primary_document_sha256=sha256_bytes(doc_text.encode("utf-8")),
            extraction_rule_version="clause-grammar-v1",
            extracted_clause_key="annual leave",
            extracted_value="999 days [L2]" if poison else "24 days [L2]",
            tenant="A",
            jurisdiction="GB",
            policy_group="field",
            effective_from=900,
            effective_to=1200,
            acquired_at=985,
            reviewer_id="counsel-uk-1",
            reviewer_trust_domain="domain-employment-legal",
        )
        self.source_registry.admit(
            rec,
            "policy-owner:v1",
            self.source_owner_priv.sign(canonical(rec.payload())),
            "legal-reviewer:v1",
            self.source_reviewer_priv.sign(canonical(rec.payload())),
        )

    def store_connections(self) -> dict[str, sqlite3.Connection]:
        return {
            "policy": self.service.boundary.db,
            "hris": self.service.mirror.db,
            "release": self.rollout.db,
            "review_dispatch": self.dispatcher.db,
            "fence": self.fence.db,
        }

    def enqueue_review(self, proposal_id: str, evidence_digest: str, now: int = 1000) -> dict[str, Any]:
        proposal = {
            "id": proposal_id,
            "tenant": "A",
            "action": "open-human-review",
            "evidence": evidence_digest,
        }
        approval = {
            "role": "privacy-reviewer",
            "digest": r61.digest(proposal),
            "expires": now + 200,
        }
        sig = self.review_signer.sign(canonical(approval))
        with self.fence.tx():
            self.fence.db.execute(
                "INSERT INTO review_outbox(proposal_id, proposal_json, approval_json, approval_sig_hex, state, receipt_digest) "
                "VALUES(?,?,?,?, 'pending', NULL)",
                (proposal_id, canonical(proposal).decode(), canonical(approval).decode(), sig.hex()),
            )
        return {"proposal_id": proposal_id, "state": "pending"}

    def dispatch_outbox_item(self, proposal_id: str, now: int = 1000, drop_ack: bool = False) -> dict[str, Any]:
        row = self.fence.db.execute(
            "SELECT proposal_json, approval_json, approval_sig_hex, state FROM review_outbox WHERE proposal_id=?",
            (proposal_id,),
        ).fetchone()
        if not row:
            raise Block("missing outbox item")
        proposal = json.loads(row[0])
        approval = json.loads(row[1])
        sig = bytes.fromhex(row[2])
        receipt = self.dispatcher.dispatch(proposal, approval, sig, now=now)
        rec_digest = r61.digest(receipt)
        self.rollout.record(proposal_id, rec_digest)
        new_state = "dispatched_unacked" if drop_ack else "acknowledged"
        with self.fence.tx():
            self.fence.db.execute(
                "UPDATE review_outbox SET state=?, receipt_digest=? WHERE proposal_id=?",
                (new_state, rec_digest, proposal_id),
            )
        return {"proposal_id": proposal_id, "state": new_state, "receipt_digest": rec_digest}

    def rotate_backup_key(self) -> str:
        new_priv = Ed25519PrivateKey.generate()
        old_v = int(self.backup_key_ref.split(":v")[1])
        new_ref = self.keys.rotate(
            "backup-signer", old_v, old_v + 1, "backup-coordinator", "domain-ops", new_priv.public_key()
        )
        self.active_backup_priv = new_priv
        self.backup_key_ref = new_ref
        return new_ref

    def close(self) -> None:
        r64.close(self.gate)
        self.rollout.close()
        self.dispatcher.db.close()


def _db_file_path(conn: sqlite3.Connection) -> str:
    return conn.execute("PRAGMA database_list").fetchone()[2]


def _extract_store_commitments(conns: dict[str, sqlite3.Connection]) -> dict[str, Any]:
    fence_db = conns["fence"]
    policy_db = conns["policy"]
    release_db = conns["release"]
    dispatch_db = conns["review_dispatch"]

    # Consumed & pending requests
    pending_rows = fence_db.execute("SELECT id, consumed FROM pending ORDER BY id").fetchall()
    consumed_commitments = [
        sha256_obj({"id": rid, "domain": "consumed-ticket"}) for rid, c in pending_rows if c == 1
    ]
    pending_ids = [rid for rid, c in pending_rows if c == 0]

    # Outbox positions
    outbox_rows = fence_db.execute(
        "SELECT outbox_id, proposal_id, state, receipt_digest FROM review_outbox ORDER BY outbox_id"
    ).fetchall()
    outbox_positions = [
        {"outbox_id": oid, "proposal_id": pid, "state": st, "receipt_digest": rd}
        for oid, pid, st, rd in outbox_rows
    ]

    # Release controller state
    rel_state = release_db.execute("SELECT generation, stable, candidate, stage FROM state WHERE id=1").fetchone()
    rel_receipts = dict(release_db.execute("SELECT id, body FROM receipts ORDER BY id").fetchall())

    # Review dispatch receipts
    disp_receipts = dict(dispatch_db.execute("SELECT id, digest FROM receipts ORDER BY id").fetchall())

    # Revocation state from policy.db (inspect all tables safely)
    policy_tables = {
        r[0] for r in policy_db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    revoked_rows = []
    if "revoked" in policy_tables:
        revoked_rows = [list(r) for r in policy_db.execute("SELECT * FROM revoked ORDER BY 1").fetchall()]
    elif "revocations" in policy_tables:
        revoked_rows = [list(r) for r in policy_db.execute("SELECT * FROM revocations ORDER BY 1").fetchall()]

    # Schema versions recorded inside stores (where present)
    schema_versions = dict(STORE_SCHEMA_VERSIONS)
    for st_name in ("fence", "release", "review_dispatch"):
        tbls = {r[0] for r in conns[st_name].execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "schema_meta" in tbls:
            row = conns[st_name].execute("SELECT schema_version FROM schema_meta WHERE store=?", (st_name,)).fetchone()
            if row:
                schema_versions[st_name] = row[0]

    return {
        "consumed_request_commitments": consumed_commitments,
        "pending_requests": pending_ids,
        "outbox_positions": outbox_positions,
        "release_controller_version": {
            "generation": rel_state[0],
            "stable_digest": rel_state[1],
            "candidate_digest": rel_state[2],
            "stage": rel_state[3],
            "receipts_digest": sha256_obj(rel_receipts),
        },
        "dispatch_receipts_digest": sha256_obj(disp_receipts),
        "dispatch_receipt_ids": sorted(disp_receipts.keys()),
        "revocation_state_digest": sha256_obj(revoked_rows),
        "store_schema_versions": schema_versions,
    }


@contextmanager
def lock_five_stores(lab: IntegratedFiveStoreLab):
    locked: list[sqlite3.Connection] = []
    try:
        for name in FIVE_STORES:
            conn = lab.store_connections()[name]
            conn.execute("BEGIN IMMEDIATE")
            locked.append(conn)
        # Dirty epoch check blocks snapshotting a partially committed mutation
        lab.fence.epoch()
        yield
    finally:
        for conn in reversed(locked):
            conn.rollback()


def backup_five_stores(
    lab: IntegratedFiveStoreLab,
    target: Path,
    witness_log: MonotonicWitnessLog,
    sequence: int,
) -> dict[str, Any]:
    """Create a coordinated five-store SQLite online backup + signed hr-recovery-v2
    manifest + append-only external monotonic witness entry + cold-start bootstrap config."""
    if type(sequence) is not int or sequence < 1:
        raise Block("invalid sequence")
    target = Path(target)
    target.mkdir(parents=True, exist_ok=False)

    with lock_five_stores(lab):
        conns = lab.store_connections()
        state = _extract_store_commitments(conns)
        # Consistency check BEFORE snapshotting: every acknowledged outbox item MUST exist in review_dispatch
        for ob in state["outbox_positions"]:
            if ob["state"] in ("acknowledged", "dispatched_unacked"):
                if ob["proposal_id"] not in state["dispatch_receipt_ids"]:
                    raise Block(f"orphan outbox record {ob['proposal_id']} missing in review_dispatch")

        store_entries: dict[str, dict[str, Any]] = {}
        for name in FIVE_STORES:
            conn = conns[name]
            dst_path = target / f"{name}.db"
            with closing(sqlite3.connect(_db_file_path(conn))) as src, closing(sqlite3.connect(dst_path)) as dst:
                src.backup(dst)
                if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise Block(f"backup integrity check failed for {name}")
            store_entries[name] = {
                "store_id": name,
                "schema_version": state["store_schema_versions"][name],
                "snapshot_generation": sequence,
                "file_hash": sha256_file(dst_path),
            }

        manifest = {
            "schema": "hr-recovery-v2",
            "sequence": sequence,
            "logical_epoch": lab.fence.epoch(),
            "fingerprint": lab.fence.fingerprint(),
            "stores": store_entries,
            "consumed_request_commitments": state["consumed_request_commitments"],
            "pending_requests": state["pending_requests"],
            "outbox_positions": state["outbox_positions"],
            "release_controller_version": state["release_controller_version"],
            "dispatch_receipts_digest": state["dispatch_receipts_digest"],
            "revocation_state_digest": state["revocation_state_digest"],
            "source_manifest_digest": lab.source_registry.manifest_digest(),
            "key_version_references": lab.keys.export_public(),
            "backup_key_ref": lab.backup_key_ref,
            "restore_dependencies": RESTORE_DEPENDENCIES,
        }

    manifest_bytes = canonical(manifest)
    sig = lab.active_backup_priv.sign(manifest_bytes)
    (target / "manifest.json").write_bytes(manifest_bytes)
    (target / "manifest.sig").write_bytes(sig)

    # Persist externalised cold-start runtime metadata (separate from live process memory).
    # In production, private keys would reside in HSM/KMS; here synthetic test keys are
    # explicitly marked as lab-only cold-start fixtures.
    cold_config = {
        "lab_only_synthetic_cold_start": True,
        "recipient_public_hex": pub_hex(lab.recipient_priv.public_key()),
        "envelope_signer_private_hex": priv_hex(lab.gate.signer),
        "fact_key1_public_hex": pub_hex(lab.fence.key),
        "fact_evidence1": lab.fence.evidence,
        "fact_sig1_hex": lab.fence.sig.hex(),
        "fact_key2_public_hex": pub_hex(lab.gate.second_key),
        "fact_claim2": lab.gate.second_claim,
        "fact_sig2_hex": lab.gate.second_sig.hex(),
        "issuer_private_hex": priv_hex(lab.service.issuer),
        "policy_author_public_hex": pub_hex(lab.service.boundary.keys["author"]),
        "policy_reviewer_public_hex": pub_hex(lab.service.boundary.keys["reviewer"]),
        "review_approver_public_hex": pub_hex(lab.review_signer.public_key()),
        "source_registry_state": lab.source_registry.export_state(),
    }
    (target / "cold_config.json").write_bytes(canonical(cold_config))

    manifest_digest = sha256_bytes(manifest_bytes)
    witness_entry = witness_log.append(sequence, manifest_digest, lab.backup_key_ref)
    return {
        "sequence": sequence,
        "manifest_digest": manifest_digest,
        "backup_key_ref": lab.backup_key_ref,
        "witness_entry": witness_entry,
    }


def verify_and_restore_five_stores(
    source_dir: Path,
    restore_dir: Path,
    key_registry: KeyRegistry,
    witness_log: MonotonicWitnessLog,
    expected_release_stable: str | None = None,
) -> dict[str, Any]:
    """Verify manifest, key rotation/revocation, monotonic witness, exact file inventory,
    schema versions, cross-store digests, outbox reconciliation, and copy all five stores
    into an isolated restore directory."""
    source_dir = Path(source_dir)
    restore_dir = Path(restore_dir)

    manifest_path = source_dir / "manifest.json"
    sig_path = source_dir / "manifest.sig"
    if not manifest_path.exists() or not sig_path.exists():
        raise Block("missing manifest or signature")

    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw)
    required_keys = {
        "schema",
        "sequence",
        "logical_epoch",
        "fingerprint",
        "stores",
        "consumed_request_commitments",
        "pending_requests",
        "outbox_positions",
        "release_controller_version",
        "dispatch_receipts_digest",
        "revocation_state_digest",
        "source_manifest_digest",
        "key_version_references",
        "backup_key_ref",
        "restore_dependencies",
    }
    if set(manifest.keys()) != required_keys or manifest["schema"] != "hr-recovery-v2":
        raise Block("manifest schema mismatch")
    if set(manifest["stores"].keys()) != set(FIVE_STORES):
        raise Block("manifest store set mismatch")

    # 1. Verify signature against CURRENT key registry (rejects wrong OR revoked backup key!)
    backup_pub = key_registry.resolve_active(manifest["backup_key_ref"])
    verify(backup_pub, manifest, sig_path.read_bytes())

    # 2. Verify against external monotonic witness log (blocks stale or forked backups!)
    latest_witness = witness_log.latest()
    actual_digest = sha256_bytes(canonical(manifest))
    if (manifest["sequence"], actual_digest) != (
        latest_witness["sequence"],
        latest_witness["manifest_digest"],
    ):
        raise Block("stale or forked recovery set against monotonic witness")

    # 3. Exact file inventory check (blocks missing OR unexpected files)
    expected_files = {f"{n}.db" for n in FIVE_STORES} | {"manifest.json", "manifest.sig", "cold_config.json"}
    actual_files = {p.name for p in source_dir.iterdir()}
    if actual_files != expected_files:
        raise Block("unexpected or missing inventory files")

    # 4. Verify source hashes & schema versions before copying
    for name in FIVE_STORES:
        st_meta = manifest["stores"][name]
        if st_meta["schema_version"] != STORE_SCHEMA_VERSIONS[name]:
            raise Block(f"manifest schema version mismatch for {name}")
        if sha256_file(source_dir / f"{name}.db") != st_meta["file_hash"]:
            raise Block(f"source database hash mismatch for {name}")

    # 5. Copy in dependency order into isolated target directory
    restore_dir.mkdir(parents=True, exist_ok=False)
    opened: dict[str, sqlite3.Connection] = {}
    try:
        for dep in manifest["restore_dependencies"]:
            name = dep["store"]
            src_file = source_dir / f"{name}.db"
            dst_file = restore_dir / f"{name}.db"
            dst_file.write_bytes(src_file.read_bytes())
            if sha256_file(dst_file) != manifest["stores"][name]["file_hash"]:
                raise Block(f"copied file digest mismatch for {name}")
            conn = sqlite3.connect(dst_file, isolation_level=None, timeout=5)
            opened[name] = conn
            if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise Block(f"restored integrity check failed for {name}")

        # 6. Cross-store reconciliation against manifest commitments
        reconciled = _extract_store_commitments(opened)
        # Check schema versions inside restored DBs
        for name, expected_sv in STORE_SCHEMA_VERSIONS.items():
            if reconciled["store_schema_versions"].get(name) != expected_sv:
                raise Block(f"restored store schema mismatch for {name}")
        # Check fence dirty bit / epoch
        fence_row = opened["fence"].execute("SELECT epoch, dirty FROM fence WHERE id=1").fetchone()
        if not fence_row or fence_row[1] != 0 or fence_row[0] != manifest["logical_epoch"]:
            raise Block("restored fence epoch or dirty bit mismatch")
        # Check consumed & pending requests
        if reconciled["consumed_request_commitments"] != manifest["consumed_request_commitments"]:
            raise Block("consumed request commitments mismatch")
        if reconciled["pending_requests"] != manifest["pending_requests"]:
            raise Block("pending requests mismatch")
        # Check release controller version & optional expected stable pin
        if reconciled["release_controller_version"] != manifest["release_controller_version"]:
            raise Block("release controller ledger mismatch")
        if expected_release_stable and reconciled["release_controller_version"]["stable_digest"] != expected_release_stable:
            raise Block("mismatched release version against expected stable pin")
        # Check review dispatch receipts digest
        if reconciled["dispatch_receipts_digest"] != manifest["dispatch_receipts_digest"]:
            raise Block("review dispatch ledger mismatch")
        # Check revocation state digest
        if reconciled["revocation_state_digest"] != manifest["revocation_state_digest"]:
            raise Block("policy revocation state mismatch")
        # Reconcile pending / unacknowledged outbox records against review_dispatch
        reconciled_outbox = []
        for ob in reconciled["outbox_positions"]:
            if ob["state"] == "dispatched_unacked":
                if ob["proposal_id"] not in reconciled["dispatch_receipt_ids"]:
                    raise Block(f"orphan unacked outbox record {ob['proposal_id']}")
                # Idempotent ack recovery: receipt exists in review_dispatch; mark acknowledged
                opened["fence"].execute(
                    "UPDATE review_outbox SET state='acknowledged' WHERE proposal_id=?",
                    (ob["proposal_id"],),
                )
                reconciled_outbox.append({"proposal_id": ob["proposal_id"], "action": "ack_recovered_idempotently"})
            elif ob["state"] == "acknowledged":
                if ob["proposal_id"] not in reconciled["dispatch_receipt_ids"]:
                    raise Block(f"orphan acknowledged outbox record {ob['proposal_id']}")
            elif ob["state"] == "pending":
                reconciled_outbox.append({"proposal_id": ob["proposal_id"], "action": "pending_preserved"})

        # Copy cold_config.json and manifest.json for isolated cold-start worker
        (restore_dir / "cold_config.json").write_bytes((source_dir / "cold_config.json").read_bytes())
        (restore_dir / "manifest.json").write_bytes(manifest_raw)
        return {
            "restored_dir": str(restore_dir),
            "sequence": manifest["sequence"],
            "logical_epoch": manifest["logical_epoch"],
            "release_generation": reconciled["release_controller_version"]["generation"],
            "outbox_reconciliation": reconciled_outbox,
            "consumed_count": len(reconciled["consumed_request_commitments"]),
            "pending_count": len(reconciled["pending_requests"]),
        }
    finally:
        for conn in opened.values():
            conn.close()


def run_cold_worker_commands(restore_dir: Path, commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Spawn a completely fresh isolated Python subprocess (`cold_worker.py`) against the
    restored five-store directory with ZERO retained parent in-memory state."""
    worker_script = Path(__file__).with_name("cold_worker.py")
    stdin_payload = "\n".join(json.dumps(cmd) for cmd in commands) + "\n"
    proc = subprocess.run(
        [sys.executable, "-I", str(worker_script), str(Path(restore_dir).resolve())],
        input=stdin_payload,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode != 0:
        raise Block(f"cold worker failed ({proc.returncode}): {proc.stderr.strip()}")
    return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
