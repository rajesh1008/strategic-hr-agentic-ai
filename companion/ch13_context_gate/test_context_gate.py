from dataclasses import replace,asdict
from datetime import date
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from context_gate import *

D=date(2026,12,2)
@pytest.fixture
def fixture():
    key=Ed25519PrivateKey.generate(); now=1000
    g=Grant('lab-sts','hr-policy','hr-reader','E1','A','employee-self-service','policy:read',3,1100)
    dr=Directory('A','E1',True,3,990)
    e=Employee('A','E1','UK','field',990,True)
    r=Request('E1','policy.lookup',1,'employee-self-service',D,D)
    ps=[Policy('P1','UK','*',date(2026,1,1),date(2027,1,1),date(2025,12,1),1,'Generic synthetic leave policy'),Policy('P2','UK','field',date(2026,1,1),date(2027,1,1),date(2026,1,1),2,'Field synthetic leave policy')]
    def go(g=g,dr=dr,e=e,r=r,ps=ps,signature=None):
        return admit(g,signature if signature is not None else key.sign(canonical(asdict(g))),key.public_key(),dr,e,r,ps,now,D)
    return g,dr,e,r,ps,go

def test_minimise(fixture):
    *_,go=fixture; content,proof=go(); assert content['policy']=='P2'; assert set(content)=={'policy','excerpt','jurisdiction','event','knowledge'}; assert len(proof)==64

@pytest.mark.parametrize('field,value',[('issuer','bad'),('audience','payroll'),('actor','other'),('scope','policy:write'),('purpose','investigation'),('subject','E2'),('tenant','B'),('expires',1000),('expires',1301),('epoch',2)])
def test_grant(fixture,field,value):
    g,*_,go=fixture
    with pytest.raises(Denied):go(g=replace(g,**{field:value}))

@pytest.mark.parametrize('field,value',[('active',False),('observed',939),('observed',1001),('tenant','B'),('employee','E2'),('epoch',4)])
def test_directory(fixture,field,value):
    _,dr,*_,go=fixture
    with pytest.raises(Denied):go(dr=replace(dr,**{field:value}))

@pytest.mark.parametrize('field,value',[('active',False),('observed',939),('observed',1001),('tenant','B'),('employee','E2'),('jurisdiction','DE')])
def test_employee(fixture,field,value):
    _,_,e,*_,go=fixture
    with pytest.raises(Denied):go(e=replace(e,**{field:value}))

@pytest.mark.parametrize('field,value',[('employee','E2'),('tool','payroll.write'),('version',2),('purpose','investigation'),('knowledge',date(2027,1,1)),('event',date(2027,1,1))])
def test_request(fixture,field,value):
    _,_,_,r,_,go=fixture
    with pytest.raises(Denied):go(r=replace(r,**{field:value}))

def test_signature(fixture):
    *_,go=fixture
    with pytest.raises(Denied):go(signature=b'0'*64)

def test_recorded_date(fixture):
    _,_,_,r,ps,go=fixture; assert go(r=replace(r,knowledge=date(2025,12,31)))[0]['policy']=='P1'

def test_unreviewed(fixture):
    _,_,_,_,ps,go=fixture; assert go(ps=[ps[0],replace(ps[1],reviewed=False)])[0]['policy']=='P1'

def test_overlap(fixture):
    _,_,_,_,ps,go=fixture
    with pytest.raises(Denied):go(ps=ps+[replace(ps[1],key='P3')])

def test_end_exclusive(fixture):
    _,_,_,_,ps,go=fixture
    with pytest.raises(Denied):go(ps=[replace(p,until=D) for p in ps])

def test_restart(fixture,tmp_path):
    *_,go=fixture; proof=go()[1]; path=tmp_path/'w.db'; w=ReadWorkflow(path); w.start('r','i'); w.checkpoint('r','i',proof); w.close(); w=ReadWorkflow(path); assert w.state('r')=='admitted'; w.finish('r','i',proof,lambda:go()[1],digest('synthetic output')); assert w.state('r')=='done'; w.close()

def test_revocation_on_resume(fixture,tmp_path):
    _,dr,*_,go=fixture; proof=go()[1]; w=ReadWorkflow(tmp_path/'w.db'); w.start('r','i');w.checkpoint('r','i',proof)
    with pytest.raises(Denied):w.finish('r','i',proof,lambda:go(dr=replace(dr,epoch=4))[1],'result')
    assert w.state('r')=='admitted';w.close()

def test_changed_evidence(fixture,tmp_path):
    _,_,e,*_,go=fixture; proof=go()[1]; w=ReadWorkflow(tmp_path/'w.db');w.start('r','i');w.checkpoint('r','i',proof)
    with pytest.raises(Denied):w.finish('r','i',proof,lambda:go(e=replace(e,observed=991))[1],'result')
    w.close()

def test_collision(tmp_path):
    w=ReadWorkflow(tmp_path/'w.db');w.start('r','i');w.start('r','i')
    with pytest.raises(Denied):w.start('r','other')
    w.close()
