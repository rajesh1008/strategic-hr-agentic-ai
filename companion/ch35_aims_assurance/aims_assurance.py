"""Synthetic evidence gate; local design, NOT an ISO conformance checker."""
from dataclasses import dataclass, replace
from datetime import date
import hashlib, json

CONTROLS = frozenset({'scope', 'impact', 'supplier', 'evaluation', 'fallback'})
@dataclass(frozen=True)
class System:
    name: str
    owner: str
    version: str
@dataclass(frozen=True)
class Evidence:
    system: str
    version: str
    control: str
    observed: date
    expires: date
    reviewer: str
    passed: bool
    payload: str
    digest: str
@dataclass(frozen=True)
class Finding:
    system: str
    version: str
    control: str
    opened: date
    severity: str
    closed: date | None = None
    retest_digest: str | None = None

def fingerprint(e):
    body = [e.system,e.version,e.control,e.observed.isoformat(),e.expires.isoformat(),e.reviewer,e.passed,e.payload]
    return hashlib.sha256(json.dumps(body,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def make_evidence(system, control, reviewer='auditor', observed=date(2026,12,1), expires=date(2027,1,1), passed=True, payload='synthetic observation'):
    e=Evidence(system.name,system.version,control,observed,expires,reviewer,passed,payload,'')
    return replace(e,digest=fingerprint(e))

def assess(systems, declared, evidence, findings, as_of, reviewers, observed_inventory):
    """Return evidence-admission status only, never certification or release authority.

    Inventory and reviewer identities are trusted mock inputs. Exact set reconciliation
    detects known omissions but not unknown systems. No external attestation.
    """
    index={s.name:s for s in systems}
    if len(index)!=len(systems) or len(declared)!=len(set(declared)) or not declared or set(declared)!=set(index):
        raise ValueError('invalid declared scope')
    blockers=[]; admitted={}
    if set(observed_inventory)!=set(declared): blockers.append('inventory_mismatch')
    for e in evidence:
        key=(e.system,e.control)
        if key in admitted: blockers.append('duplicate:'+':'.join(key)); continue
        s=index.get(e.system)
        if (s is None or e.control not in CONTROLS or e.version!=s.version or
            e.reviewer not in reviewers or e.reviewer==s.owner or
            not e.observed<=as_of<e.expires or type(e.passed) is not bool or
            not e.payload or fingerprint(e)!=e.digest):
            blockers.append('invalid:'+':'.join(key)); continue
        admitted[key]=e
        if not e.passed: blockers.append('failed:'+':'.join(key))
    expected={(s,c) for s in declared for c in CONTROLS}
    for key in sorted(expected-set(admitted)): blockers.append('missing:'+':'.join(key))
    for f in findings:
        key=(f.system,f.control); e=admitted.get(key); s=index.get(f.system)
        if s is None or f.control not in CONTROLS or f.version!=s.version or f.opened>as_of or f.severity not in {'critical','major','minor'}:
            blockers.append('invalid_finding:'+':'.join(key)); continue
        # Every tracked finding must have a later, passing, version-bound retest.
        if not (f.closed and f.opened<f.closed<=as_of and e and e.passed and f.opened<e.observed<=f.closed and e.digest==f.retest_digest):
            blockers.append('unresolved:'+':'.join(key))
    return {'status':'BLOCKED' if blockers else 'LOCAL_EVIDENCE_READY','blockers':sorted(blockers),
            'admitted':len(expected & set(admitted)), 'expected':len(expected),
            'production_authorised':False,'iso_conformance_verified':False}

def demo():
    s=[System('policy-reader','hr-owner','v2'),System('case-router','service-owner','v3')]
    es=[make_evidence(x,c) for x in s for c in sorted(CONTROLS)]
    d=[x.name for x in s]; now=date(2026,12,3); reviewers={'auditor'}
    e=next(x for x in es if x.system==d[0] and x.control=='evaluation')
    finding=Finding(d[0],'v2','evaluation',date(2026,11,30),'critical')
    closed=replace(finding,closed=date(2026,12,2),retest_digest=e.digest)
    def run(ev=es, f=(), inv=d): return assess(s,d,ev,f,now,reviewers,inv)
    return {'complete_declared':run(), 'open_critical':run(f=[finding]), 'retested':run(f=[closed]),
            'known_omission':run(inv=d+['shadow-assistant']),
            'hidden_omission':{'gate':run(), 'actual_synthetic_inventory':d+['shadow-assistant'], 'acceptance':'FAIL: undiscovered system outside both declared and observed inventories'}}

if __name__=='__main__': print(json.dumps(demo(),indent=2))
