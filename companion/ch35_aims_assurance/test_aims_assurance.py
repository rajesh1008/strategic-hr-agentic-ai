from dataclasses import replace
from datetime import date
import pytest
from aims_assurance import *

S=System('reader','owner','v2'); NOW=date(2026,12,3); ES=[make_evidence(S,c) for c in sorted(CONTROLS)]
def run(es=ES,fs=(),inv=('reader',),systems=(S,),declared=('reader',),reviewers=frozenset({'auditor'})):
    return assess(systems,declared,es,fs,NOW,reviewers,inv)
def resigned(e,**kw):
    x=replace(e,**kw);return replace(x,digest=fingerprint(x))

def test_ready_not_certification():
    r=run(); assert r['status']=='LOCAL_EVIDENCE_READY' and r['admitted']==5 and not r['production_authorised'] and not r['iso_conformance_verified']
@pytest.mark.parametrize('i',range(5))
def test_missing_control(i): assert run(ES[:i]+ES[i+1:])['status']=='BLOCKED'
@pytest.mark.parametrize('kwargs',[{'version':'v1'},{'reviewer':'owner'},{'reviewer':'unknown'},{'observed':date(2026,12,4)},{'expires':NOW},{'system':'other'},{'control':'invented'},{'payload':''},{'passed':1}])
def test_invalid_even_with_recomputed_digest(kwargs):
    assert run([resigned(ES[0],**kwargs)]+ES[1:])['status']=='BLOCKED'
def test_tamper(): assert run([replace(ES[0],payload='edited')]+ES[1:])['status']=='BLOCKED'
def test_failed(): assert run([resigned(ES[0],passed=False)]+ES[1:])['status']=='BLOCKED'
def test_duplicate(): assert run(ES+[ES[0]])['status']=='BLOCKED'
def test_known_omission(): assert 'inventory_mismatch' in run(inv=('reader','shadow'))['blockers']
@pytest.mark.parametrize('declared',[(),('reader','reader'),('other',)])
def test_scope(declared):
    with pytest.raises(ValueError):run(declared=declared)

def finding(): return Finding('reader','v2',ES[0].control,date(2026,11,30),'critical')
def test_open_critical(): assert run(fs=[finding()])['status']=='BLOCKED'
def test_retested(): assert run(fs=[replace(finding(),closed=date(2026,12,2),retest_digest=ES[0].digest)])['status']=='LOCAL_EVIDENCE_READY'
@pytest.mark.parametrize('kw',[{'retest_digest':'wrong'},{'closed':date(2026,12,4)},{'opened':date(2026,12,1)},{'version':'v1'},{'severity':'unknown'}])
def test_invalid_closure(kw):
    f=replace(finding(),closed=date(2026,12,2),retest_digest=ES[0].digest);assert run(fs=[replace(f,**kw)])['status']=='BLOCKED'
def test_hidden_omission_negative_regression():
    r=demo()['hidden_omission']; assert r['gate']['status']=='LOCAL_EVIDENCE_READY' and len(r['actual_synthetic_inventory'])==3 and r['acceptance'].startswith('FAIL')
def test_permutation(): assert run(ES[::-1])==run()
