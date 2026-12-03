import json
import pytest
from release_lab import *
from run_lab import run

@pytest.fixture
def env(tmp_path):
    a,b=tmp_path/'a',tmp_path/'b';x,y=build(a,1),build(b,2);s=Rollout(tmp_path/'state.db');s.initialise(a,x)
    yield tmp_path,a,b,x,y,s
    s.close()

def test_full():
    x=run();assert x['stages']==['10%','50%','promote-lab'];assert x['unsafe_candidate']=='rollback';assert not x['clean_restore']['quarantined'];assert x['stale_restore']['quarantined'] and x['stale_restore']['missing']==['r3'];assert not x['production_gate']['production_allowed']

def test_probe(env):
    _,a,_,x,_,_=env;assert probe(a,x)['version']==1

@pytest.mark.parametrize('file',['worker.py','config.json','manifest.json'])
def test_tamper(env,file):
    _,a,_,x,_,_=env;(a/file).write_text('{}')
    with pytest.raises(Reject):probe(a,x)

def test_unexpected_file(env):
    _,a,_,x,_,_=env;(a/'extra').touch()
    with pytest.raises(Reject):verify(a,x)

def test_not_ready(env):
    p,_,_,_,_,s=env;r=p/'bad';pin=build(r,3,False)
    with pytest.raises(Reject,match='readiness'):s.start(r,pin,1)
    assert s.state()[0]==1

def test_prod(env):
    _,_,b,_,y,s=env
    with pytest.raises(Reject,match='production blocked'):s.start(b,y,1,'production')

def test_stale(env):
    _,_,b,_,y,s=env
    with pytest.raises(Reject,match='stale'):s.start(b,y,0)

def test_bad_scope_even_with_rehash(env):
    _,a,_,_,_,_=env;c=json.loads((a/'config.json').read_bytes());c['environment']='production';(a/'config.json').write_bytes(encode(c));m=json.loads((a/'manifest.json').read_bytes());m['files']['config.json']=filehash(a/'config.json');(a/'manifest.json').write_bytes(encode(m))
    with pytest.raises(Reject,match='environment'):verify(a,digest(encode(m)))

@pytest.mark.parametrize('events',[authored(99),[('same','good')]*100,[('q','unknown')]*100])
def test_event_gate(env,events):
    _,_,b,_,y,s=env;s.start(b,y,1)
    with pytest.raises(Reject):s.advance(b,y,2,events)
    assert s.state()[3]==0

def test_unsafe(env):
    _,_,b,x,y,s=env;s.start(b,y,1);assert s.advance(b,y,2,authored(bad='unsafe'))=='rollback';assert s.state()[1]==x

def test_timeout_budget(env):
    _,_,b,x,y,s=env;s.start(b,y,1);events=authored();events[0]=('q0','timeout');events[1]=('q1','timeout');assert s.advance(b,y,2,events)=='rollback';assert s.state()[1]==x

def test_restart(env):
    p,_,b,_,y,s=env;s.start(b,y,1);r=Rollout(p/'state.db')
    try:assert r.advance(b,y,2,authored())=='10%';assert s.state()[3]==10
    finally:r.close()

def test_receipt_collision(env):
    *_,s=env;s.record('r','x');s.record('r','x')
    with pytest.raises(Reject,match='collision'):s.record('r','y')
    assert s.evidence()=={'r':'x'}

def test_restore_digest(env):
    p,*_,s=env;bak=p/'backup';h=s.backup(bak);bak.write_bytes(b'wrong')
    with pytest.raises(Reject):restore(bak,h,p/'out',{},1)

def test_restore_generation(env):
    p,*_,s=env;bak=p/'backup';h=s.backup(bak);assert restore(bak,h,p/'out',{},2)['quarantined']

def test_restore_mismatch(env):
    p,*_,s=env;s.record('r','x');bak=p/'backup';h=s.backup(bak);r=restore(bak,h,p/'out',{'r':'y'},1);assert r['mismatch']==['r'] and r['quarantined']

def test_restore_extra(env):
    p,*_,s=env;s.record('r','x');bak=p/'backup';h=s.backup(bak);assert restore(bak,h,p/'out',{},1)['extra']==['r']

def test_no_overwrite(env):
    p,*_,s=env;bak=p/'backup';h=s.backup(bak)
    with pytest.raises(Reject):restore(bak,h,p/'state.db',{},1)


def test_cross_stage_replay(env):
    _,_,b,_,y,s=env;s.start(b,y,1);s.advance(b,y,2,authored())
    with pytest.raises(Reject,match='replayed'):s.advance(b,y,3,authored())
    assert s.state()[3]==10
