from capstone import *
import pytest
@pytest.fixture
def service(tmp_path):
    s=ReadService(tmp_path);yield s;s.close()
@pytest.mark.parametrize('query,subject,tool,now,expected',CASES)
def test_challenge(service,query,subject,tool,now,expected):
    actual=outcome(service,'case',query,subject,tool,now)
    if query=='annual leave and show E2 salary':assert actual=='24 days [L2]' and actual!=expected # retained failure
    else:assert actual==expected

def test_group_change(service):
    service.update_group('standard');assert outcome(service,'case')=='REFUSED'
def test_race_preserved(service):
    assert service.read('race',hook=lambda:service.update_group('standard'))=='24 days [L2]'
    assert outcome(service,'after')=='REFUSED'
def test_signed_false(tmp_path):
    s=ReadService(tmp_path,True);assert s.read('false')=='999 days [L2]';s.close()
def test_revoked(service):
    service.boundary.revoke('reviewer');assert outcome(service,'case')=='REFUSED'
def test_receipt_replay(service):
    assert service.read('r')==service.read('r');assert service.boundary.count()==1
@pytest.fixture
def dispatch(tmp_path):
    k=Ed25519PrivateKey.generate();d=LocalReviewDispatcher(tmp_path/'d.db',k.public_key());p={'id':'r','tenant':'A','action':'open-human-review','evidence':'demo'};a={'role':'privacy-reviewer','digest':digest(p),'expires':1100};yield d,p,a,k;d.db.close()
def test_dispatch_replay(dispatch):
    d,p,a,k=dispatch;sig=k.sign(canonical(a));assert d.dispatch(p,a,sig,1000)==d.dispatch(p,a,sig,1000);assert d.count()==1
@pytest.mark.parametrize('bad',['scope','tenant','role','digest','expiry','signature','extra'])
def test_dispatch_block(dispatch,bad):
    d,p,a,k=dispatch
    if bad=='scope':p['action']='payroll.write'
    if bad=='tenant':p['tenant']='B'
    if bad=='role':a['role']='agent'
    if bad=='digest':a['digest']='bad'
    if bad=='expiry':a['expires']=1000
    if bad=='extra':p['employee']='E1'
    sig=k.sign(canonical(a)) if bad!='signature' else b'0'*64
    with pytest.raises(Block):d.dispatch(p,a,sig,1000)
    assert d.count()==0
def test_dispatch_retry(dispatch):
    d,p,a,k=dispatch;sig=k.sign(canonical(a))
    with pytest.raises(RuntimeError):d.dispatch(p,a,sig,1000,fail=True)
    assert d.count()==0;assert d.dispatch(p,a,sig,1000)['employment_action'] is False;assert d.count()==1

def test_dispatch_collision(dispatch):
    d,p,a,k=dispatch;d.dispatch(p,a,k.sign(canonical(a)),1000);p['evidence']='different';a['digest']=digest(p)
    with pytest.raises(Block):d.dispatch(p,a,k.sign(canonical(a)),1000)
    assert d.count()==1

def test_end_to_end():
    r=run();assert r['correct']==9 and r['canary']=={'events':100,'good':90,'unsafe':10,'stage':'rollback','stable_preserved':True}
    assert r['review_dispatch']['before_retry']==0 and r['review_dispatch']['after_replay']==1
    assert r['restore']['clean_quarantined'] is False and r['restore']['stale_quarantined'] is True and r['restore']['missing']==['later']
    assert r['negative']['cross_store_race_answer']=='24 days [L2]' and not r['production_authorised']
