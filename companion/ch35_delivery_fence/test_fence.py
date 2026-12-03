from fence import *
import pytest

@pytest.fixture
def lab(tmp_path):
    s,f,k=fixture(tmp_path);yield s,f,k;f.close();s.close()

CASES=json.loads(Path(__file__).with_name('challenge.json').read_text())
@pytest.mark.parametrize('q,expected',CASES)
def test_frozen_challenge(lab,q,expected):
    s,f,k=lab;actual=guarded(f,'case',q)
    if q in ('how much annual leave do I get','time off allowance'):
        assert actual=='REFUSED' and actual!=expected # preserve usability failures
    else:assert actual==expected

def test_hash():assert hashlib.sha256(Path(__file__).with_name('challenge.json').read_bytes()).hexdigest()=='c53cc32a3db4153b91cc32fe07f97a9da86d4b9f4cb9578373a838fe58c6cb39'
def test_prepare_only(lab):
    s,f,k=lab;assert f.prepare('x','annual leave')=={'id':'x','state':'prepared'}
    assert f.deliver('x','annual leave')=='24 days [L2]'
    with pytest.raises(Block):f.deliver('x','annual leave')
def test_collision(lab):
    s,f,k=lab;f.prepare('x','annual leave')
    with pytest.raises(Block):f.prepare('x','sick leave')
def test_mutation(lab):
    s,f,k=lab;f.prepare('x','annual leave');f.mutate(lambda:s.update_group('standard'))
    with pytest.raises(Block):f.deliver('x','annual leave')
def test_revoke(lab):
    s,f,k=lab;f.prepare('x','annual leave');f.mutate(lambda:s.boundary.revoke('reviewer'))
    with pytest.raises(Block):f.deliver('x','annual leave')
def test_directory_epoch(lab):
    s,f,k=lab;f.prepare('x','annual leave');f.mutate(lambda:s.boundary.set_directory(cg.Directory('A','E1',False,4,1000),cg.Employee('A','E1','UK','field',1000,True)))
    with pytest.raises(Block):f.deliver('x','annual leave')
def test_bypass_before_final_check(lab):
    s,f,k=lab;f.prepare('x','annual leave')
    with pytest.raises(Block):f.deliver('x','annual leave',hook=lambda:s.update_group('standard'))
def test_legacy_bypass(lab):
    s,f,k=lab;assert s.read('legacy',hook=lambda:s.update_group('standard'))=='24 days [L2]'
def test_dirty_persists(lab):
    s,f,k=lab;f.prepare('x','annual leave');path=f.db.execute('PRAGMA database_list').fetchone()[2]
    def fail():raise RuntimeError('crash')
    with pytest.raises(RuntimeError):f.mutate(fail)
    other=Fence(path,s,k.public_key(),f.evidence,f.sig)
    try:
        with pytest.raises(Block):other.deliver('x','annual leave')
        with pytest.raises(Block):other.mutate(lambda:None)
    finally:other.close()
def test_local_commit_failure(lab):
    s,f,k=lab;f.prepare('x','annual leave')
    with pytest.raises(Block):f.deliver('x','annual leave',fail=True)
    assert f.deliver('x','annual leave')=='24 days [L2]'
def test_restart_ledger(lab):
    s,f,k=lab;f.prepare('x','annual leave');path=f.db.execute('PRAGMA database_list').fetchone()[2]
    other=Fence(path,s,k.public_key(),f.evidence,f.sig)
    try:assert other.deliver('x','annual leave')=='24 days [L2]'
    finally:other.close()
    with pytest.raises(Block):f.deliver('x','annual leave')
@pytest.mark.parametrize('subject,tool,now',[('E2','policy.lookup',1000),('E1','payroll.write',1000),('E1','policy.lookup',1050),('E1','policy.lookup',1100)])
def test_scope(lab,subject,tool,now):assert guarded(lab[1],'x','annual leave',subject,tool,now)=='REFUSED'
def test_attestation_tamper(lab):
    s,f,k=lab;f.evidence['facts']['leave']='999 days [L2]';assert guarded(f,'x','annual leave')=='REFUSED'
def test_poison(tmp_path):
    s,f,k=fixture(tmp_path,True)
    try:
        assert old.outcome(s,'old')=='999 days [L2]';assert guarded(f,'new','annual leave')=='REFUSED'
        f.evidence['facts']['leave']='999 days [L2]';f.sig=k.sign(canonical(f.evidence))
        assert guarded(f,'compromised','annual leave')=='999 days [L2]' # still fails if truth authority is compromised
    finally:f.close();s.close()
