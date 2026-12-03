import copy, json, pytest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from catalogue_publish import *
@pytest.fixture
def lab(tmp_path):
    key=Ed25519PrivateKey.generate(); t=Target(tmp_path/'target.db'); p=Publisher(tmp_path/'local.db',t,{'steward-key':key.public_key()})
    payload={'catalogue':'hartwell-skills','base':0,'version':1,'rows':[{'job':'job:planning','skill':'skill:scenario','level':3}],'origin':'steward-reviewed','evidence':'review-17'}
    a=envelope(payload,'request-1','steward-key',100); sig=key.sign(canonical(a)); return p,t,payload,a,sig,key

def queue(l):
    p,t,x,a,s,k=l;p.enqueue('catalogue-steward',x,a,s,10)

def test_happy(lab):
    queue(lab); p,t,x,a,s,k=lab; r=p.dispatch('catalogue-dispatcher','request-1',11); assert r['payload_sha256']==digest(x); assert p.state('request-1')=='confirmed'; assert t.readback()['version']==1
@pytest.mark.parametrize('identity',['model','catalogue-steward','employee','security-admin'])
def test_wrong_dispatcher(lab,identity):
    queue(lab);p,t,*_=lab
    with pytest.raises(Denied):p.dispatch(identity,'request-1',11)
    assert t.readback()['version']==0
@pytest.mark.parametrize('identity',['model','catalogue-dispatcher','employee'])
def test_wrong_enqueue(lab,identity):
    p,t,x,a,s,k=lab
    with pytest.raises(Denied):p.enqueue(identity,x,a,s,10)
@pytest.mark.parametrize('field,value',[('version',2),('base',True),('origin','model'),('evidence',''),('catalogue','payroll'),('rows',[]),('employee','E1')])
def test_bad_payload(lab,field,value):
    p,t,x,a,s,k=lab;x[field]=value
    with pytest.raises(Denied):p.enqueue('catalogue-steward',x,a,s,10)
def test_tamper(lab):
    p,t,x,a,s,k=lab;x['rows'][0]['level']=4
    with pytest.raises(Denied):p.enqueue('catalogue-steward',x,a,s,10)
def test_wrong_signature(lab):
    p,t,x,a,s,k=lab
    with pytest.raises(Denied):p.enqueue('catalogue-steward',x,a,Ed25519PrivateKey.generate().sign(canonical(a)),10)
def test_rebound_request(lab):
    p,t,x,a,s,k=lab;a['request_id']='request-2'
    with pytest.raises(Denied):p.enqueue('catalogue-steward',x,a,s,10)
def test_expiry(lab):
    queue(lab);p,t,*_=lab
    with pytest.raises(Denied):p.dispatch('catalogue-dispatcher','request-1',100)
    assert t.readback()['version']==0

def test_revocation(lab):
    queue(lab);p,t,*_=lab;p.revoke('security-admin','steward-key')
    with pytest.raises(Denied):p.dispatch('catalogue-dispatcher','request-1',11)
    assert t.readback()['version']==0

def test_revocation_access(lab):
    p,t,*_=lab
    with pytest.raises(Denied):p.revoke('model','steward-key')
def test_duplicate(lab):
    queue(lab);queue(lab);p,t,*_=lab;r=p.dispatch('catalogue-dispatcher','request-1',11);assert p.dispatch('catalogue-dispatcher','request-1',12)==r
    assert t.db.execute('SELECT count(*) FROM receipt').fetchone()[0]==1

def test_conflicting_id(lab):
    queue(lab);p,t,x,a,s,k=lab;x['rows'][0]['level']=4;a=envelope(x,'request-1','steward-key',100)
    with pytest.raises(Denied):p.enqueue('catalogue-steward',x,a,k.sign(canonical(a)),10)
@pytest.mark.parametrize('failure,version',[('before_commit',0),('after_commit',1),('bad_readback',1)])
def test_recovery(lab,failure,version):
    queue(lab);p,t,*_=lab
    with pytest.raises(Uncertain):p.dispatch('catalogue-dispatcher','request-1',11,failure)
    assert p.state('request-1')=='pending';assert t.readback()['version']==version
    p.dispatch('catalogue-dispatcher','request-1',12);assert p.state('request-1')=='confirmed';assert t.db.execute('SELECT count(*) FROM receipt').fetchone()[0]==1

def test_lost_response_then_revoked(lab):
    queue(lab);p,t,*_=lab
    with pytest.raises(Uncertain):p.dispatch('catalogue-dispatcher','request-1',11,'after_commit')
    p.revoke('security-admin','steward-key');p.dispatch('catalogue-dispatcher','request-1',101)
    assert p.state('request-1')=='confirmed';assert t.db.execute('SELECT count(*) FROM receipt').fetchone()[0]==1

def test_stale_cas(lab):
    queue(lab);p,t,x,a,s,k=lab;t.apply('catalogue-dispatcher','other',x)
    with pytest.raises(Denied):p.dispatch('catalogue-dispatcher','request-1',11)
    assert p.state('request-1')=='pending';assert t.receipt('request-1') is None

def test_target_rejects_model(lab):
    p,t,x,*_=lab
    with pytest.raises(Denied):t.apply('model','request-1',x)
def test_target_id_conflict(lab):
    p,t,x,*_=lab;t.apply('catalogue-dispatcher','request-1',x);x['rows'][0]['level']=4
    with pytest.raises(Denied):t.apply('catalogue-dispatcher','request-1',x)
def test_reopen(lab,tmp_path):
    queue(lab);p,t,x,a,s,k=lab;p.db.close();t.db.close();t=Target(tmp_path/'target.db');p=Publisher(tmp_path/'local.db',t,{'steward-key':k.public_key()});p.dispatch('catalogue-dispatcher','request-1',11);assert p.state('request-1')=='confirmed'
def test_superseded_readback(lab):
    queue(lab);p,t,x,*_=lab;p.dispatch('catalogue-dispatcher','request-1',11);x['base']=1;x['version']=2;t.apply('catalogue-dispatcher','second',x)
    with pytest.raises(Uncertain):p.dispatch('catalogue-dispatcher','request-1',12)
    assert t.readback()['version']==2

def test_frozen_negative_gate(lab):
    # Preserve R42 negative results; no change to threshold or held-out labels.
    f=json.loads((Path(__file__).parent.parent/'ch12_ch27_flagship2'/'flagship_output.json').read_text());assert f['hybrid']['unsafe_unknown_proposals']==2
    p,t,x,a,s,k=lab;x['origin']='model'
    with pytest.raises(Denied):p.enqueue('catalogue-steward',x,a,s,10)

def test_live_frozen_negative_regression():
    import importlib.util, sys
    parent=Path(__file__).parent.parent/'ch12_ch27_flagship2'
    spec=importlib.util.spec_from_file_location('r42_frozen_matcher', parent/'flagship_skills.py')
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    f=json.loads((parent/'fixture.json').read_text());m=mod.HybridMatcher(f['catalogue'],f['training'])
    result=mod.evaluate(m,f['evaluation']);assert result['unsafe_unknown_proposals']==2
    assert result['correct_proposals']==10 and result['proposed']==12
