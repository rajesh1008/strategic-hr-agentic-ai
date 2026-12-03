"""R66 Multi-Layer DPDP Retention, Erasure, Restore-Time Obligation & S.O. 5458(E) Lab.

Extends R59 `ch06_dpdp_retention` beyond in-memory dictionaries to a multi-layer
enterprise data estate:
  - source_db, cache, retrieval_index, vector_store, backup_snapshot, audit_log,
    external_processor.
  - Enforces legal holds, DPDP Rule 8(3) minimum log-retention separation (Phase 3
    commencement 13 May 2027; S.O. 5458(E) 5 Oct 2026 / eff 6 Oct 2026 textual order),
    processor signed erasure receipts, and restore-time erasure obligations so restoring
    an older backup never resurrects an erased data principal.
  - Explicitly preserves the R59 negative regression: an undeclared shadow replica
    outside the independent inventory still retains synthetic data (FAIL privacy gate).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from typing import Any


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256_obj(obj: Any) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


DECLARED_LAYERS = (
    "source_db",
    "cache",
    "retrieval_index",
    "vector_store",
    "backup_snapshot",
    "audit_log",
    "external_processor",
)


@dataclass
class MultiLayerDPDPEstate:
    """Synthetic multi-layer HR data estate for DPDP retention & erasure verification."""

    stores: dict[str, dict[str, dict[str, Any]]] = field(
        default_factory=lambda: {layer: {} for layer in DECLARED_LAYERS}
    )
    undeclared_shadow_replica: dict[str, dict[str, Any]] = field(default_factory=dict)
    legal_holds: set[str] = field(default_factory=set)
    erasure_obligations: dict[str, dict[str, Any]] = field(default_factory=dict)
    processor_receipts: dict[str, dict[str, Any]] = field(default_factory=dict)

    def ingest_synthetic_subject(
        self,
        subject_id: str,
        payload: dict[str, Any],
        replicate_to_undeclared: bool = False,
    ) -> None:
        for layer in DECLARED_LAYERS:
            if layer == "audit_log":
                self.stores[layer][subject_id] = {
                    "event": "ingested",
                    "subject_hash": sha256_obj({"sub": subject_id}),
                    "rule_8_3_log": True,
                }
            else:
                self.stores[layer][subject_id] = dict(payload)
        if replicate_to_undeclared:
            self.undeclared_shadow_replica[subject_id] = dict(payload)

    def place_legal_hold(self, subject_id: str) -> None:
        self.legal_holds.add(subject_id)

    def issue_processor_receipt(self, subject_id: str, timestamp: str) -> dict[str, Any]:
        # External processor deletes its copy and issues verifiable receipt digest
        self.stores["external_processor"].pop(subject_id, None)
        body = {
            "processor": "synthetic-hr-processor-1",
            "subject_id": subject_id,
            "erased_at": timestamp,
            "status": "ERASED",
        }
        receipt = {**body, "digest": sha256_obj(body)}
        self.processor_receipts[subject_id] = receipt
        return receipt

    def execute_erasure(
        self,
        subject_id: str,
        requested_at: str,
        phase: str = "phase3_2027_05_13",
    ) -> dict[str, Any]:
        """Execute coordinated multi-layer erasure respecting legal holds, Rule 8(3)
        minimum audit-log retention, processor receipt verification, and backup
        restore-time erasure obligations."""
        if subject_id in self.legal_holds:
            return {
                "subject_id": subject_id,
                "status": "BLOCKED_LEGAL_HOLD",
                "erased_layers": [],
                "retained_layers": list(DECLARED_LAYERS),
                "dpdp_instrument": "G.S.R. 846(E) / S.O. 5458(E)",
                "phase": phase,
            }

        erased_online = []
        for layer in ("source_db", "cache", "retrieval_index", "vector_store"):
            if subject_id in self.stores[layer]:
                del self.stores[layer][subject_id]
                erased_online.append(layer)

        # Backup snapshots are immutable media: register mandatory restore-time erasure obligation
        if subject_id in self.stores["backup_snapshot"]:
            self.erasure_obligations[subject_id] = {
                "subject_id": subject_id,
                "requested_at": requested_at,
                "must_purge_on_restore": True,
                "obligation_digest": sha256_obj({"subject_id": subject_id, "requested_at": requested_at}),
            }

        # Rule 8(3) minimum traffic/processing log preserved in pseudonymous hashed form
        rule_8_3_retained = subject_id in self.stores["audit_log"]

        # Verify external processor receipt (must exist and match digest, and processor store must be empty)
        receipt = self.processor_receipts.get(subject_id)
        processor_verified = (
            receipt is not None
            and receipt.get("digest") == sha256_obj({k: v for k, v in receipt.items() if k != "digest"})
            and subject_id not in self.stores["external_processor"]
        )

        # Check all declared live layers for residual data
        declared_residue = [
            layer
            for layer in ("source_db", "cache", "retrieval_index", "vector_store", "external_processor")
            if subject_id in self.stores[layer]
        ]

        if declared_residue or not processor_verified:
            status = "PENDING_PROCESSOR_OR_RESIDUE"
        else:
            status = "LOCAL_DECLARED_ERASURE_COMPLETE"

        return {
            "subject_id": subject_id,
            "status": status,
            "erased_online_layers": erased_online,
            "backup_restore_obligation_registered": subject_id in self.erasure_obligations,
            "rule_8_3_pseudonymous_log_retained": rule_8_3_retained,
            "processor_receipt_verified": processor_verified,
            "declared_residue": declared_residue,
            "complete_erasure_certified": False,  # Cannot certify without independent infrastructure discovery
        }

    def restore_from_backup_with_obligations(self) -> dict[str, Any]:
        """Simulate restoring source_db from backup_snapshot while enforcing the
        restore-time erasure obligation ledger so erased subjects are never resurrected."""
        restored = {}
        purged_on_restore = []
        for sub_id, rec in self.stores["backup_snapshot"].items():
            if sub_id in self.erasure_obligations:
                purged_on_restore.append(sub_id)
                continue
            restored[sub_id] = dict(rec)
        self.stores["source_db"] = restored
        return {
            "restored_subjects": sorted(restored.keys()),
            "purged_on_restore": sorted(purged_on_restore),
        }

    def independent_discovery_audit(self, subject_id: str) -> dict[str, Any]:
        """Simulates an independent infrastructure discovery check revealing any
        undeclared shadow replica residue (retains R59 negative privacy gate)."""
        hidden_present = subject_id in self.undeclared_shadow_replica
        return {
            "subject_id": subject_id,
            "undeclared_replica_residue_found": hidden_present,
            "privacy_acceptance_gate": "FAIL" if hidden_present else "PASS_SYNTHETIC_DECLARED_SCOPE",
        }
