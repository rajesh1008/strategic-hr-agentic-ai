from retention import *
from dataclasses import replace
import pytest
D=date(2027,8,1); P={'vendor','backup'}
R=Record('synthetic','R1','closed-case',date(2026,5,1),date(2027,5,1),False,True,('primary','vendor','backup'))
A=('privacy_reviewer',digest(R)); E=[receipt(R,x) for x in R.locations]; O={x:False for x in R.locations}
@pytest.mark.parametrize('changes,out',[
 ({},'PROPOSE_ERASURE'),({'hold':True},'RESTRICT_RETAIN'),({'purpose_end':None},'RESTRICT_RETAIN'),({'purpose_end':date(2028,1,1)},'RESTRICT_RETAIN'),({'retain_until':None},'RESTRICT_RETAIN'),({'retain_until':date(2028,1,1)},'RESTRICT_RETAIN'),({'approved_schedule':False},'REVIEW'),({'locations':()},'REVIEW'),({'locations':('vendor',)},'REVIEW'),({'locations':('primary','unknown')},'REVIEW'),({'locations':('primary','primary')},'REVIEW')])
def test_plan(changes,out): assert plan(replace(R,**changes),D,P)==out
@pytest.mark.parametrize('approval,receipts,observations,out',[(A,E,O,'LOCAL_READBACK_COMPLETE'),(('agent',digest(R)),E,O,'BLOCKED'),(A,E[:-1],O,'PENDING_EVIDENCE'),(A,E+[E[0]],O,'PENDING_EVIDENCE'),(A,E,{'primary':False},'PENDING_EVIDENCE'),(A,E,dict(O,backup=True),'QUARANTINE'),(A,[receipt(replace(R,tenant='other'),x) for x in R.locations],O,'PENDING_EVIDENCE')])
def test_evidence(approval,receipts,observations,out): assert verify(R,D,P,approval,receipts,observations)==out
@pytest.mark.parametrize('change',[{'hold':True},{'version':2},{'retain_until':date(2028,1,1)},{'locations':('primary','vendor')}])
def test_stale_approval(change): assert verify(replace(R,**change),D,P,A,E,O)=='BLOCKED'
def test_false_attestation_negative():
    # Caller omits a real replica from the inventory: contract cannot see it.
    assert verify(R,D,P,A,E,O)=='LOCAL_READBACK_COMPLETE'
    actual_present=dict(O,unknown_replica=True)
    assert actual_present['unknown_replica'] # release gate fails despite local completion
