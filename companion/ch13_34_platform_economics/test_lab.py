import pytest, sqlite3
from lab import *

def rows(n=10): return [{'unit':'A','effective':'2026-01-01','count':n}]
def put(p,r=None,b='b',t='t',k='2026-02-01',**kw):
    r=rows() if r is None else r
    return p.ingest(t,b,k,r,len(r),digest(r),**kw)
def test_replay():
    p=Platform(':memory:'); assert put(p)=='committed'; assert put(p)=='replayed'; assert p.snapshot('t','2026-01-01','2026-02-01')['total']==10
def test_collision():
    p=Platform(':memory:');put(p)
    with pytest.raises(ValueError):put(p,rows(11))
def test_atomic(tmp_path):
    path=tmp_path/'p.db';p=Platform(path)
    with pytest.raises(RuntimeError):put(p,fail=True)
    p.db.close();p=Platform(path);assert p.snapshot('t','2026-01-01','2026-02-01')['total']==0;assert put(p)=='committed'
def test_vintages():
    a=run();assert [a[x]['total'] for x in ['original','corrected','later']]==[110,115,70]
def test_tenant():
    p=Platform(':memory:');put(p);assert p.snapshot('other','2026-01-01','2026-02-01')['total']==0
def test_future():
    p=Platform(':memory:');put(p);assert p.snapshot('t','2026-01-01','2026-01-31')['total']==0
def test_manifest():
    p=Platform(':memory:')
    with pytest.raises(ValueError):p.ingest('t','b','2026-02-01',rows(),2,digest(rows()))
def test_hash():
    p=Platform(':memory:')
    with pytest.raises(ValueError):p.ingest('t','b','2026-02-01',rows(),1,'bad')
@pytest.mark.parametrize('r',[rows(-1),rows(True),rows(1.5),[{'unit':'A','effective':'2026-01-01','count':1,'salary':2}],rows()*2,[{'unit':'','effective':'2026-01-01','count':1}],[{'unit':'A','effective':'wrong','count':1}]])
def test_bad_rows(r):
    with pytest.raises(ValueError):put(Platform(':memory:'),r)
def test_same_recorded_conflict():
    p=Platform(':memory:');put(p)
    with pytest.raises(sqlite3.IntegrityError):put(p,rows(11),b='other')
def test_digest_stability():
    assert run()['corrected']['snapshot_digest']==run()['corrected']['snapshot_digest']
def test_economics():
    a=run()['economics'];assert a['capacity_only']['net_hours']==1250;assert a['capacity_only']['surplus']==-18000;assert a['partial_conversion']['surplus']==0;assert a['high_conversion']['surplus']==18000;assert a['high_conversion']['worker_dividend']==4500
@pytest.mark.parametrize('hours,exceptions,share',[(1251,600,25),(0,12001,25),(0,600,101),(-1,600,25),(True,600,25)])
def test_bad_economics(hours,exceptions,share):
    with pytest.raises(ValueError):scenario(12000,12,3,2,15,exceptions,hours,30,6000,12000,share)
def test_conservation():
    for s in run()['economics'].values():assert s['worker_dividend']+s['retained_surplus']==s['surplus']
def test_untrusted_manifest_negative():
    p=Platform(':memory:');assert put(p,rows(9999))=='committed';assert p.snapshot('t','2026-01-01','2026-02-01')['total']==9999 # integrity not source truth
