"""Synthetic readiness laboratory. No statutory dates or live data inferred."""
from dataclasses import dataclass, asdict
from datetime import date
import json, hashlib

@dataclass(frozen=True)
class Record:
    tenant: str
    record: str
    purpose: str
    purpose_end: date | None
    retain_until: date | None
    hold: bool
    approved_schedule: bool
    locations: tuple[str, ...]
    version: int = 1

def plan(r, now, approved_processors):
    if not r.approved_schedule or not r.locations or len(set(r.locations)) != len(r.locations):
        return 'REVIEW'
    if 'primary' not in r.locations or any(x not in approved_processors | {'primary'} for x in r.locations):
        return 'REVIEW'
    if r.hold or r.purpose_end is None or r.purpose_end > now or r.retain_until is None or now < r.retain_until:
        return 'RESTRICT_RETAIN'
    return 'PROPOSE_ERASURE'

def digest(r):
    return hashlib.sha256(json.dumps(asdict(r),default=str,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def verify(r, now, approved_processors, approval, receipts, observed_present):
    # approval/observations are trusted local test inputs, not authentication.
    if plan(r,now,approved_processors) != 'PROPOSE_ERASURE': return 'BLOCKED'
    if approval != ('privacy_reviewer', digest(r)): return 'BLOCKED'
    expected = {(r.tenant,r.record,r.version,x,digest(r),'deleted') for x in r.locations}
    if len(receipts)!=len(expected) or set(receipts)!=expected: return 'PENDING_EVIDENCE'
    if set(observed_present)!=set(r.locations): return 'PENDING_EVIDENCE'
    if any(observed_present.values()): return 'QUARANTINE'
    return 'LOCAL_READBACK_COMPLETE'

def receipt(r,loc): return (r.tenant,r.record,r.version,loc,digest(r),'deleted')
