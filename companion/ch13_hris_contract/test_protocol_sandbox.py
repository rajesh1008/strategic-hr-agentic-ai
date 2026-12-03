"""Tests for R66 OAuth2/OIDC, SCIM Deprovisioning, Versioned MCP & Paginated Delta Sandbox."""

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from protocol_sandbox import (
    OIDCAndSCIMGateway,
    PaginatedDeltaConnector,
    ProtocolBlock,
    invoke_mcp_tool,
    issue_oidc_token,
)


def _setup_gateway():
    priv = Ed25519PrivateKey.generate()
    gw = OIDCAndSCIMGateway("https://sts.hartwell.synthetic", "hr-mcp-gateway", priv.public_key())
    gw.scim_upsert_user("tenant-a", "emp-1", True)
    return priv, gw


def test_oidc_mcp_read_only_and_scim_deprovisioning():
    priv, gw = _setup_gateway()
    tok = issue_oidc_token(
        priv,
        {
            "iss": "https://sts.hartwell.synthetic",
            "aud": "hr-mcp-gateway",
            "sub": "emp-1",
            "tid": "tenant-a",
            "actor_type": "model-agent",
            "scp": ["policy:read"],
            "nbf": 900,
            "exp": 1200,
            "jti": "tok-1",
        },
    )
    res = invoke_mcp_tool(
        gw, tok, 1000, "tenant-a", "hr.policy.lookup@2.0",
        {"subject": "emp-1", "jurisdiction": "GB", "topic": "leave", "as_of": "2026-12-03"},
    )
    assert res["mode"] == "read-only"
    assert res["consequential_write_executed"] is False
    assert res["live_vendor_interoperability_tested"] is False

    # SCIM deprovisioning immediately blocks subsequent calls with the still-unexpired token
    gw.scim_upsert_user("tenant-a", "emp-1", False)
    with pytest.raises(ProtocolBlock, match="deprovisioned via SCIM"):
        invoke_mcp_tool(
            gw, tok, 1005, "tenant-a", "hr.policy.lookup@2.0",
            {"subject": "emp-1", "jurisdiction": "GB", "topic": "leave", "as_of": "2026-12-03"},
        )


def test_model_agent_prohibited_from_write_scopes_and_unversioned_tools():
    priv, gw = _setup_gateway()
    bad_tok = issue_oidc_token(
        priv,
        {
            "iss": "https://sts.hartwell.synthetic",
            "aud": "hr-mcp-gateway",
            "sub": "emp-1",
            "tid": "tenant-a",
            "actor_type": "model-agent",
            "scp": ["policy:read", "payroll:write"],
            "nbf": 900,
            "exp": 1200,
            "jti": "tok-write",
        },
    )
    with pytest.raises(ProtocolBlock, match="prohibited from write"):
        gw.verify_token(bad_tok, 1000, "policy:read", "tenant-a")

    with pytest.raises(ProtocolBlock, match="unregistered or unversioned"):
        invoke_mcp_tool(gw, bad_tok, 1000, "tenant-a", "hr.policy.lookup", {})


def test_cross_tenant_expiry_and_replay_blocked():
    priv, gw = _setup_gateway()
    tok = issue_oidc_token(
        priv,
        {
            "iss": "https://sts.hartwell.synthetic",
            "aud": "hr-mcp-gateway",
            "sub": "emp-1",
            "tid": "tenant-a",
            "actor_type": "model-agent",
            "scp": ["policy:read"],
            "nbf": 900,
            "exp": 1100,
            "jti": "tok-once",
        },
    )
    with pytest.raises(ProtocolBlock, match="cross-tenant"):
        gw.verify_token(tok, 1000, "policy:read", "tenant-b")
    with pytest.raises(ProtocolBlock, match="expired"):
        gw.verify_token(tok, 1100, "policy:read", "tenant-a")
    assert gw.verify_token(tok, 1000, "policy:read", "tenant-a", single_use=True)["sub"] == "emp-1"
    with pytest.raises(ProtocolBlock, match="replayed"):
        gw.verify_token(tok, 1001, "policy:read", "tenant-a", single_use=True)


def test_paginated_delta_cursor_crash_recovery_and_tombstones():
    conn = PaginatedDeltaConnector("workday")
    p1 = {
        "vendor": "workday",
        "schema": "hris-delta-v2",
        "prev_cursor": None,
        "next_cursor": "cur-1",
        "events": [{"op": "upsert", "employee_id": "E1", "data": {"jur": "GB"}}, {"op": "upsert", "employee_id": "E2", "data": {"jur": "IN"}}],
    }
    # Crash before commit leaves cursor untouched
    with pytest.raises(RuntimeError):
        conn.apply_page(p1, fail_before_commit=True)
    assert conn.committed_cursor is None and conn.records == {}

    # Retry page 1 succeeds
    r1 = conn.apply_page(p1)
    assert r1["committed_cursor"] == "cur-1" and r1["active_count"] == 2

    # Page 2 tombstones E2
    p2 = {
        "vendor": "workday",
        "schema": "hris-delta-v2",
        "prev_cursor": "cur-1",
        "next_cursor": "cur-2",
        "events": [{"op": "tombstone", "employee_id": "E2"}],
    }
    r2 = conn.apply_page(p2)
    assert r2["active_count"] == 1 and r2["tombstone_count"] == 1 and "E2" not in conn.records

    # Replaying old page 1 blocked by cursor check
    with pytest.raises(ProtocolBlock, match="out-of-order"):
        conn.apply_page(p1)
