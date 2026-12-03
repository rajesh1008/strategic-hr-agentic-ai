import pytest
from remittance_gate import *
from copy import deepcopy

def fixture(tmp_path):
    a=Ed25519PrivateKey.generate();b=Ed25519PrivateKey.generate();s=ReceiptStore(tmp_path/'receipts.db',a.public_key(),b.public_key()); rows=[dict(employee='synthetic-a',period='2026-11',scheme='PF-DEMO',rule_version='demo-v1',paise=300000),dict(employee='synthetic-b',period='2026-11',scheme='PF-DEMO',rule_version='demo-v1',paise=216000)];p=proposal('synthetic-batch','2026-11','PF-DEMO',rows,rows,200); sig={'reviewer':sign(a,p,'reviewer'),'finance':sign(b,p,'finance')};return s,p,sig,a,b
@pytest.mark.parametrize('zone,skill,base',[(z,k,BASE[z][i]) for z in BASE for i,k in enumerate(SKILLS)])
def test_wage(zone,skill,base):
    r=wage_review(zone,skill,date(2026,11,30),date(2026,12,2),annexure=1,normal_full_month_attested=True,comparable_pay=D('20000'));assert r['base_candidate']==base and r['status']=='review_only_not_admitted'
@pytest.mark.parametrize('z,k,ann,normal,w',[(4,'skilled',1,True,date(2026,11,30)),(1,'unknown',1,True,date(2026,11,30)),(1,'skilled',2,True,date(2026,11,30)),(1,'skilled',1,False,date(2026,11,30)),(1,'skilled',1,True,date(2026,5,22))])
def test_wage_block(z,k,ann,normal,w):
    with pytest.raises(Review): wage_review(z,k,w,date(2026,12,2),annexure=ann,normal_full_month_attested=normal,comparable_pay=D(1))
@pytest.mark.parametrize('fault',[None,'before_commit','after_commit'])
def test_recovery(tmp_path,fault):
    s,p,sig,a,b=fixture(tmp_path)
    if fault:
        with pytest.raises(RuntimeError):s.submit(p,sig,100,identity='synthetic-dispatcher',fault=fault)
        assert bool(s.lookup(p['batch_id']))==(fault=='after_commit')
    rec=s.submit(p,sig,100,identity='synthetic-dispatcher');assert confirmed(p,rec);assert s.submit(p,sig,100,identity='synthetic-dispatcher')==rec;assert s.db.execute('SELECT count(*) FROM receipts').fetchone()[0]==1
@pytest.mark.parametrize('case',['expired','model','revoked','missing','swapped','tampered'])
def test_denials(tmp_path,case):
    s,p,sig,a,b=fixture(tmp_path);now=100;identity='synthetic-dispatcher'
    if case=='expired':now=200
    elif case=='model':identity='model'
    elif case=='revoked':s.revoked.add('reviewer')
    elif case=='missing':sig.pop('finance')
    elif case=='swapped':sig['finance']=sig['reviewer']
    else:p['total_paise']+=1
    with pytest.raises(Review):s.submit(p,sig,now,identity=identity)
    assert s.lookup(p['batch_id']) is None

def test_offset(tmp_path):
    s,p,sig,a,b=fixture(tmp_path);r=deepcopy(p['rows']);r[0]['paise']-=10000;r[1]['paise']+=10000
    with pytest.raises(Review):proposal(p['batch_id'],p['period'],p['scheme'],p['rows'],r,200)
def test_collision(tmp_path):
    s,p,sig,a,b=fixture(tmp_path);s.submit(p,sig,100,identity='synthetic-dispatcher');r=deepcopy(p['rows']);r[0]['paise']+=100;other=proposal(p['batch_id'],p['period'],p['scheme'],r,r,200);new={'reviewer':sign(a,other,'reviewer'),'finance':sign(b,other,'finance')}
    with pytest.raises(Review):s.submit(other,new,100,identity='synthetic-dispatcher')
def test_readback(tmp_path):
    s,p,sig,a,b=fixture(tmp_path);rec=s.submit(p,sig,100,identity='synthetic-dispatcher');rec['rows_digest']='bad';assert not confirmed(p,rec);assert confirmed(p,s.lookup(p['batch_id']))

def test_distinct_keys(tmp_path):
    key=Ed25519PrivateKey.generate().public_key()
    with pytest.raises(Review): ReceiptStore(tmp_path/'x.db',key,key)
