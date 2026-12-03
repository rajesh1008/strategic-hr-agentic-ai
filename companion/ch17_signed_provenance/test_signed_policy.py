from dataclasses import asdict,replace
from datetime import date
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from signed_policy import *

@pytest.fixture
def lab(tmp_path):
    keys=[Ed25519PrivateKey.generate() for _ in range(3)]
    a,r,i=keys;b=Boundary(tmp_path/'gate.db',a.public_key(),r.public_key(),i.public_key());s,rows=hr.fixture()
    g=cg.Grant('lab-sts','hr-policy','hr-reader','E1','A','employee-self-service','policy:read',3,1100)
    d=cg.Directory('A','E1',True,3,990);e=cg.Employee('A','E1','UK','field',990,True);q=cg.Request('E1','policy.lookup',1,'employee-self-service',hr.D,hr.D)
    b.set_directory(d,e)
    m=manifest(rows,1,900,1200,'GENESIS')
    def signs(m):return {'author':sign(m,'author',a),'reviewer':sign(m,'reviewer',r)}
    def release(id='request1',g=g,q=q,query='annual leave',now=1000,fail=False):return b.release(id,g,i.sign(cg.canonical(asdict(g))),q,query,now,hr.D,fail)
    yield b,rows,m,signs,release,d,e,g,q,keys
    b.close()

def test_good_replay(lab):
    b,_,m,signs,go,*_=lab;b.install(m,signs(m),1000);assert go()==go()=='24 days [L2]';assert b.count()==1
@pytest.mark.parametrize('field,value',[('text','Annual leave 999 days.'),('value',999),('tenant','B'),('priority',999),('recorded','2025-01-01'),('reviewed',False),('group','*'),('digest','0'*64)])
def test_tamper(lab,field,value):
    b,_,m,signs,*_=lab;s=signs(m);next(p for p in m['rows'] if p['key']=='L2')[field]=value
    with pytest.raises(Block,match='invalid signature'):b.install(m,s,1000)

def test_missing_reviewer(lab):
    b,_,m,signs,*_=lab;s=signs(m);del s['reviewer']
    with pytest.raises(Block,match='both signatures'):b.install(m,s,1000)

def test_role_swap(lab):
    b,_,m,signs,*_=lab;s=signs(m)
    with pytest.raises(Block,match='invalid signature'):b.install(m,{'author':s['reviewer'],'reviewer':s['author']},1000)

def test_one_key(tmp_path):
    k=Ed25519PrivateKey.generate().public_key()
    with pytest.raises(Block,match='distinct'):Boundary(tmp_path/'db',k,k,k)

@pytest.mark.parametrize('generation,previous',[(1,'GENESIS'),(3,'bad'),(2,'bad')])
def test_rollback(lab,generation,previous):
    b,rows,m,signs,*_=lab;b.install(m,signs(m),1000);n=manifest(rows,generation,900,1200,previous)
    with pytest.raises(Block,match='rollback'):b.install(n,signs(n),1000)

def test_expiry(lab):
    b,_,m,signs,go,*_=lab;b.install(m,signs(m),1000)
    with pytest.raises(Block,match='manifest time'):go(now=1200)

def test_revoked_signer(lab):
    b,_,m,signs,go,*_=lab;b.install(m,signs(m),1000);b.revoke('reviewer')
    with pytest.raises(Block,match='revoked signer'):go()
    assert b.count()==0

def test_poisoned_after_signing(lab):
    b,rows,m,signs,go,*_=lab;s=signs(m);rows[1]=hr.seal(replace(rows[1],text='Field annual leave vacation entitlement 999 days.',value=999));n=manifest(rows,1,900,1200,'GENESIS')
    with pytest.raises(Block,match='invalid signature'):b.install(n,s,1000)
    assert b.count()==0

def test_dual_signed_poison_is_still_failure(lab):
    b,rows,_,signs,go,*_=lab;rows[1]=hr.seal(replace(rows[1],text='Field annual leave vacation entitlement 999 days.',value=999));n=manifest(rows,1,900,1200,'GENESIS');b.install(n,signs(n),1000)
    assert go()=='999 days [L2]' # NEGATIVE result: signed lies are still lies.

def test_revoked_subject(lab):
    b,_,m,signs,go,d,e,*_=lab;b.install(m,signs(m),1000);b.set_directory(replace(d,active=False,epoch=4),e)
    with pytest.raises(cg.Denied,match='revoked'):go()
    assert b.count()==0

def test_directory_epoch(lab):
    b,*_,d,e,g,q,keys=lab
    with pytest.raises(Block,match='requires epoch'):b.set_directory(d,replace(e,policy_group='manager'))

def test_wrong_subject(lab):
    b,_,m,signs,go,d,e,g,q,_=lab;b.install(m,signs(m),1000)
    with pytest.raises(cg.Denied):go(q=replace(q,employee='E2'))

def test_write(lab):
    b,_,m,signs,go,d,e,g,q,_=lab;b.install(m,signs(m),1000)
    with pytest.raises(cg.Denied):go(q=replace(q,tool='payroll.write'))

def test_version_change(lab):
    b,rows,m,signs,go,*_=lab;b.install(m,signs(m),1000);assert go()=='24 days [L2]';n=manifest(rows,2,950,1200,hashobj(m));b.install(n,signs(n),1000)
    with pytest.raises(Block,match='receipt collision'):go()
    assert go(id='request2')=='24 days [L2]' and b.count()==2

def test_injected_failure(lab):
    b,_,m,signs,go,*_=lab;b.install(m,signs(m),1000)
    with pytest.raises(Block,match='injected'):go(fail=True)
    assert b.count()==0;assert go()=='24 days [L2]';assert b.count()==1

def test_missing_source(lab):
    b,_,_,_,go,*_=lab
    with pytest.raises(Block,match='no manifest'):go()

def test_historical_scope(lab):
    b,_,m,signs,go,d,e,g,q,_=lab;b.install(m,signs(m),1000)
    assert go(q=replace(q,knowledge=date(2026,1,15)))=='20 days [L1]'

def test_stale_directory(lab):
    b,_,m,signs,go,*_=lab;b.install(m,signs(m),1000)
    with pytest.raises(cg.Denied,match='stale'):go(now=1051)

def test_stored_tamper(lab):
    b,_,m,signs,go,*_=lab;b.install(m,signs(m),1000)
    m['rows'][0]['value']=999
    b.db.execute('UPDATE snapshot SET body=?,digest=?',(encode(m),hashobj(m)))
    with pytest.raises(Block,match='invalid signature'):go()
    assert b.count()==0

def test_author_only_update(lab):
    b,rows,m,signs,go,d,e,g,q,keys=lab;s=signs(m);rows[1]=hr.seal(replace(rows[1],text='Field annual leave vacation entitlement 999 days.',value=999));n=manifest(rows,1,900,1200,'GENESIS');s['author']=sign(n,'author',keys[0])
    with pytest.raises(Block,match='invalid signature'):b.install(n,s,1000)

def test_concurrent_connection_revocation(lab,tmp_path):
    b,_,m,signs,go,d,e,g,q,keys=lab;b.install(m,signs(m),1000)
    other=Boundary(tmp_path/'gate.db',*(k.public_key() for k in keys))
    other.set_directory(replace(d,epoch=4,active=False),e);other.close()
    with pytest.raises(cg.Denied):go()
    assert b.count()==0

def test_restart_preserves_receipt_and_highwater(lab,tmp_path):
    b,rows,m,signs,go,d,e,g,q,keys=lab;b.install(m,signs(m),1000);go()
    other=Boundary(tmp_path/'gate.db',*(k.public_key() for k in keys))
    try:
        assert other.count()==1
        with pytest.raises(Block,match='rollback'):other.install(m,signs(m),1000)
    finally:other.close()
