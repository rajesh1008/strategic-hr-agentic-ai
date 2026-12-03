import copy, pytest
from workforce import FIXTURE, plan, Pilot, reviews, run

def fixture(**kw):
    f=copy.deepcopy(FIXTURE);f.update(kw);return f

def test_baseline():
    p=plan(FIXTURE);assert p['baseline_hours']==2400 and p['net_hours']==1250 and p['unallocated_hours']==0 and not p['blockers']

def test_fte_not_heads(): assert plan(FIXTURE)['net_fte_equivalent']==pytest.approx(1250/360)
def test_economics(): assert plan(FIXTURE)['economics']['surplus']=='-18000'
def test_exception_surge(): assert 'overallocated_capacity' in plan(fixture(exceptions=2400))['blockers']
def test_growth(): assert plan(fixture(volume=15000))['unallocated_hours']==350
def test_cash_double_count(): assert 'overallocated_capacity' in plan(fixture(cash_hours=600))['blockers']
def test_cash_replan(): assert not plan(fixture(cash_hours=600,allocation={'learning':400,'service_backlog':50,'quality_improvement':200}))['blockers']
def test_manager_surge():
    f=fixture();f['manager']['p_flag']=.6;assert 'manager_capacity' in plan(f)['blockers']
@pytest.mark.parametrize('kw',[{'volume':0},{'productive_hours_per_fte':0},{'exceptions':12001},{'volume':True},{'reports':101},{'tenant':'other'},{'employee_id':'x'},{'cash_hours':1251},{'rate':-1}])
def test_bad_inputs(kw):
    with pytest.raises(ValueError): plan(fixture(**kw))
def test_person_field():
    f=fixture();f['allocation']['person_id']=1
    with pytest.raises(ValueError): plan(f)
def test_manager_invalid():
    f=fixture();f['manager']['p_flag']=1.1
    with pytest.raises(ValueError): plan(f)
def test_digest_changes(): assert plan(fixture(volume=15000))['input_digest']!=plan(FIXTURE)['input_digest']
def test_replay_and_collision(tmp_path):
    db=Pilot(tmp_path/'test.db');s,d=db.propose('p',FIXTURE);assert db.propose('p',FIXTURE)==(s,d)
    with pytest.raises(ValueError): db.propose('p',fixture(volume=15000))
def test_restart(tmp_path):
    path=tmp_path/'p.db';db=Pilot(path);s,d=db.propose('p',FIXTURE);db.db.close();other=Pilot(path);assert other.state('p')==s;assert other.review('p',d,reviews(d))['state']=='LOCAL_REVIEW_READY'
def test_rollback():
    db=Pilot(':memory:');s,d=db.propose('p',FIXTURE)
    with pytest.raises(RuntimeError): db.review('p',d,reviews(d),fail=True)
    assert db.state('p')=='PROPOSED'
def test_blocked():
    db=Pilot(':memory:');s,d=db.propose('p',fixture(exceptions=2400));assert s=='BLOCKED'
    with pytest.raises(ValueError):db.review('p',d,reviews(d))
@pytest.mark.parametrize('variant',['missing','same_actor','stale','wrong_role','reject'])
def test_review_contract(variant):
    db=Pilot(':memory:');s,d=db.propose('p',FIXTURE);r=reviews(d)
    if variant=='missing':r.pop()
    if variant=='same_actor':r[0]['actor']=r[1]['actor']
    if variant=='stale':r[0]['digest']='wrong'
    if variant=='wrong_role':r[0]['role']='agent'
    if variant=='reject':r[0]['outcome']='rejected'
    with pytest.raises(ValueError):db.review('p',d,r)
    assert db.state('p')=='PROPOSED'
def test_no_dispatch():
    db=Pilot(':memory:');s,d=db.propose('p',FIXTURE);r=db.review('p',d,reviews(d));assert not r['production_authorised'] and not r['employment_action']
def test_negative_consultation_preserved():
    r=run()['negative_consultation_truth'];assert not r['actual_consultation'] and r['gate']['state']=='LOCAL_REVIEW_READY' and r['acceptance'].startswith('FAIL')
