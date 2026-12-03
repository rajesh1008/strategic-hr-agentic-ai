"""R66 OAuth2/OIDC Token Boundary, SCIM Deprovisioning, Versioned MCP Tool Contract,
and Paginated Delta/Tombstone HRIS Mock Sandbox (Req 3.3, 3.4, 3.11).

HONEST LIMIT: This is a local executable protocol sandbox with synthetic Ed25519
tokens and mock vendor feeds; `live_vendor_interoperability_tested` is explicitly False.
"""

from __future__ import annotations

import base64
import hashlib
import json
from typing import Any
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


class ProtocolBlock(ValueError):
    pass


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64u(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


# ---------------------------------------------------------------------------
# 1. OAuth2 / OIDC EdDSA JWT Sandbox + SCIM Deprovisioning + Replay Guard
# ---------------------------------------------------------------------------

FORBIDDEN_MODEL_SCOPES = frozenset({"payroll:write", "hris:write", "termination:execute", "comp:approve"})


def issue_oidc_token(private_key: Ed25519PrivateKey, claims: dict[str, Any]) -> str:
    header = {"alg": "EdDSA", "typ": "JWT", "kid": claims.get("kid", "sts-v1")}
    h_seg = _b64u(canonical(header))
    p_seg = _b64u(canonical(claims))
    signing_input = f"{h_seg}.{p_seg}".encode("ascii")
    sig = _b64u(private_key.sign(signing_input))
    return f"{h_seg}.{p_seg}.{sig}"


class OIDCAndSCIMGateway:
    def __init__(self, issuer: str, audience: str, public_key: Ed25519PublicKey) -> None:
        self.issuer = issuer
        self.audience = audience
        self.public_key = public_key
        self.scim_active_subjects: dict[tuple[str, str], bool] = {}
        self.revoked_jti: set[str] = set()
        self.consumed_jti: set[str] = set()

    def scim_upsert_user(self, tenant: str, subject: str, active: bool) -> dict[str, Any]:
        self.scim_active_subjects[(tenant, subject)] = bool(active)
        return {"schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"], "id": subject, "active": bool(active)}

    def revoke_token(self, jti: str) -> None:
        self.revoked_jti.add(jti)

    def verify_token(
        self,
        token: str,
        now: int,
        required_scope: str,
        expected_tenant: str,
        single_use: bool = False,
    ) -> dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise ProtocolBlock("malformed JWT")
        signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
        try:
            self.public_key.verify(_unb64u(parts[2]), signing_input)
        except (InvalidSignature, ValueError) as e:
            raise ProtocolBlock("invalid token signature") from e

        claims = json.loads(_unb64u(parts[1]))
        if claims.get("iss") != self.issuer or claims.get("aud") != self.audience:
            raise ProtocolBlock("issuer or audience mismatch")
        if claims.get("tid") != expected_tenant:
            raise ProtocolBlock("cross-tenant token rejected")
        if not (claims.get("nbf", 0) <= now < claims.get("exp", 0)):
            raise ProtocolBlock("token expired or not yet valid")
        jti = claims.get("jti", "")
        if not jti or jti in self.revoked_jti or (single_use and jti in self.consumed_jti):
            raise ProtocolBlock("token revoked or replayed")

        # SCIM active check (immediate deprovisioning enforcement)
        sub = claims.get("sub", "")
        if not self.scim_active_subjects.get((expected_tenant, sub), False):
            raise ProtocolBlock("subject inactive or deprovisioned via SCIM")

        scopes = set(claims.get("scp", []))
        # Enforce mandatory execution boundary: model-facing tokens may NEVER carry write/approve scopes
        if claims.get("actor_type") == "model-agent" and (scopes & FORBIDDEN_MODEL_SCOPES):
            raise ProtocolBlock("model-facing identity prohibited from write or approval scopes")
        if required_scope not in scopes:
            raise ProtocolBlock("missing required scope")

        if single_use:
            self.consumed_jti.add(jti)
        return claims


# ---------------------------------------------------------------------------
# 2. Versioned MCP Tool Contract Registry (Read-Only / Proposal-Only Boundary)
# ---------------------------------------------------------------------------

MCP_TOOL_CONTRACTS = {
    "hr.policy.lookup@2.0": {
        "mode": "read-only",
        "required_scope": "policy:read",
        "allowed_args": {"subject", "jurisdiction", "topic", "as_of"},
    },
    "hr.compensation.propose@2.0": {
        "mode": "proposal-only",
        "required_scope": "comp:propose",
        "allowed_args": {"cycle_id", "job_family", "proposal_digest"},
    },
}


def invoke_mcp_tool(
    gateway: OIDCAndSCIMGateway,
    token: str,
    now: int,
    tenant: str,
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    if tool_name not in MCP_TOOL_CONTRACTS:
        raise ProtocolBlock(f"unregistered or unversioned MCP tool: {tool_name}")
    contract = MCP_TOOL_CONTRACTS[tool_name]
    claims = gateway.verify_token(token, now, contract["required_scope"], tenant)
    if set(arguments.keys()) != contract["allowed_args"]:
        raise ProtocolBlock("MCP argument schema mismatch")
    return {
        "tool": tool_name,
        "mode": contract["mode"],
        "subject": claims["sub"],
        "tenant": tenant,
        "consequential_write_executed": False,
        "live_vendor_interoperability_tested": False,
    }


# ---------------------------------------------------------------------------
# 3. Paginated Delta / Tombstone Mock HRIS Connector (Cursor Recovery)
# ---------------------------------------------------------------------------

class PaginatedDeltaConnector:
    """Mock paginated delta connector supporting continuation tokens, tombstones,
    schema-version pinning, and cursor crash recovery across vendor profiles."""

    SUPPORTED_VENDORS = ("workday", "sap_successfactors", "oracle_hcm", "servicenow")

    def __init__(self, vendor: str, expected_schema: str = "hris-delta-v2") -> None:
        if vendor not in self.SUPPORTED_VENDORS:
            raise ProtocolBlock("unsupported vendor profile")
        self.vendor = vendor
        self.expected_schema = expected_schema
        self.committed_cursor: str | None = None
        self.records: dict[str, dict[str, Any]] = {}
        self.tombstones: set[str] = set()

    def apply_page(self, page: dict[str, Any], fail_before_commit: bool = False) -> dict[str, Any]:
        if page.get("vendor") != self.vendor or page.get("schema") != self.expected_schema:
            raise ProtocolBlock("vendor or schema version mismatch")
        if page.get("prev_cursor") != self.committed_cursor:
            raise ProtocolBlock("out-of-order continuation cursor")

        staged_records = dict(self.records)
        staged_tombstones = set(self.tombstones)
        for ev in page["events"]:
            eid = ev["employee_id"]
            if ev["op"] == "tombstone":
                staged_records.pop(eid, None)
                staged_tombstones.add(eid)
            elif ev["op"] == "upsert":
                staged_tombstones.discard(eid)
                staged_records[eid] = dict(ev["data"])
            else:
                raise ProtocolBlock("unknown delta op")

        if fail_before_commit:
            raise RuntimeError("injected crash before cursor commit")

        self.records = staged_records
        self.tombstones = staged_tombstones
        self.committed_cursor = page["next_cursor"]
        return {
            "vendor": self.vendor,
            "committed_cursor": self.committed_cursor,
            "active_count": len(self.records),
            "tombstone_count": len(self.tombstones),
            "live_vendor_interoperability_tested": False,
        }
