from recovery import *
import pytest
@pytest.fixture
def lab(tmp_path):
    l=r.fixture(tmp_path/'live');yield l;close(l[-1])
def invoke(l,op,rid='one',**kw):return l[-1].dispatch(r.request(l[4],op,rid=rid,**kw))
def test_recovery(tmp_path):
    x=run(tmp_path);assert x['latest_consumed_replay']=={'state':'REFUSED'};assert x['latest_pending_accept']['answer']=='24 days [L2]';assert x['stale_set_current_witness']=='BLOCKED';assert x['stale_set_stale_witness']['answer']=='24 days [L2]' # retained failure
@pytest.mark.parametrize('name',NAMES)
def test_tampered(lab,tmp_path,name):
    k=Ed25519PrivateKey.generate();p=tmp_path/'set';w=backup(lab[-1],p,k,1)
    with (p/(name+'.db')).open('ab') as f:f.write(b'bad')
    with pytest.raises(Block):restore(lab[-1],p,tmp_path/'out',k.public_key(),w)
def test_dirty(lab,tmp_path):
    lab[1].db.execute('UPDATE fence SET dirty=1')
    with pytest.raises(Block):backup(lab[-1],tmp_path/'set',Ed25519PrivateKey.generate(),1)
def test_missing(lab,tmp_path):
    k=Ed25519PrivateKey.generate();p=tmp_path/'set';w=backup(lab[-1],p,k,1);(p/'hris.db').unlink()
    with pytest.raises(Block):restore(lab[-1],p,tmp_path/'out',k.public_key(),w)
def test_extra(lab,tmp_path):
    k=Ed25519PrivateKey.generate();p=tmp_path/'set';w=backup(lab[-1],p,k,1);(p/'extra').touch()
    with pytest.raises(Block):restore(lab[-1],p,tmp_path/'out',k.public_key(),w)
def test_wrong_key(lab,tmp_path):
    k=Ed25519PrivateKey.generate();p=tmp_path/'set';w=backup(lab[-1],p,k,1)
    with pytest.raises(Block):restore(lab[-1],p,tmp_path/'out',Ed25519PrivateKey.generate().public_key(),w)
def test_revoked_restore(lab,tmp_path):
    g=lab[-1];g.f.mutate(lambda:g.f.service.boundary.revoke('reviewer'));k=Ed25519PrivateKey.generate();p=tmp_path/'set';w=backup(g,p,k,1);h=restore(g,p,tmp_path/'out',k.public_key(),w)
    try:assert h.dispatch(r.request(lab[4],'stage'))=={'state':'REFUSED'}
    finally:close(h)
def test_recovery_after_context_change(lab,tmp_path):
    assert invoke(lab,'stage')['state']=='staged';g=lab[-1];g.f.mutate(lambda:g.f.service.update_group('standard'));k=Ed25519PrivateKey.generate();p=tmp_path/'set';w=backup(g,p,k,1);h=restore(g,p,tmp_path/'out',k.public_key(),w)
    try:assert h.dispatch(r.request(lab[4],'accept',rid='one'))=={'state':'REFUSED'}
    finally:close(h)
def test_source_good(lab):
    k=Ed25519PrivateKey.generate();d=document();h=SourceGate(lab[-1],k.public_key(),d,k.sign(canonical(d)))
    assert h.dispatch(r.request(lab[4],'stage'))['state']=='staged';assert h.dispatch(r.request(lab[4],'accept'))['answer']=='24 days [L2]'
@pytest.mark.parametrize('doc',[DOC.replace('field','standard'),DOC+'extra',DOC.replace('24','024'),DOC.replace('GB','US')])
def test_source_scope(lab,doc):
    k=Ed25519PrivateKey.generate();d=document(doc);h=SourceGate(lab[-1],k.public_key(),d,k.sign(canonical(d)));assert h.dispatch(r.request(lab[4],'stage'))=={'state':'REFUSED'}
def test_source_overlap(lab):
    k=lab[2];d=document()
    with pytest.raises(Block):SourceGate(lab[-1],k.public_key(),d,k.sign(canonical(d)))
def test_source_poison(tmp_path):
    l=r.fixture(tmp_path,True);s,f,k,k2,recipient,g=l
    try:
        f.evidence['facts']['leave']='999 days [L2]';f.sig=k.sign(canonical(f.evidence));g.second_claim['facts']['leave']='999 days [L2]';g.second_sig=k2.sign(canonical(g.second_claim));root=Ed25519PrivateKey.generate();d=document();h=SourceGate(g,root.public_key(),d,root.sign(canonical(d)));assert h.dispatch(r.request(recipient,'stage'))=={'state':'REFUSED'}
        d=document(DOC.replace('24','999'));h=SourceGate(g,root.public_key(),d,root.sign(canonical(d)));assert h.dispatch(r.request(recipient,'stage',rid='y'))['state']=='staged';assert h.dispatch(r.request(recipient,'accept',rid='y'))['answer']=='999 days [L2]' # all source roots compromised
    finally:close(g)
def test_source_signature(lab):
    k=Ed25519PrivateKey.generate();d=document();h=SourceGate(lab[-1],k.public_key(),d,k.sign(canonical(d)));d['document']=DOC.replace('24','999');assert h.dispatch(r.request(lab[4],'stage'))=={'state':'REFUSED'}
