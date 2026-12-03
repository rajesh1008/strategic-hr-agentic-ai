from datetime import date
from pathlib import Path
import json
import pytest
from flagship_skills import *
D=date.fromisoformat
NOW=D('2026-12-02')
def edge(s='job',r='requires',t='skill',eff='2026-01-01',until=None,recorded='2026-01-01',status='approved',reviewer='owner'):
    return Edge(s,r,t,D(eff),D(until) if until else None,D(recorded),'v','ref',reviewer,status)

def test_bitemporal_record():
    old=edge();new=edge(eff='2026-06-01',recorded='2026-07-01',status='withdrawn')
    g=Catalogue([old,new]);assert g.view(D('2026-06-02'),D('2026-06-30'))==(old,);assert not g.view(D('2026-06-02'),D('2026-07-01'));assert g.view(D('2026-05-01'),NOW)==(old,)
def test_proposed_cannot_override_approved():
    old=edge();p=edge(recorded='2026-07-01',status='proposed',reviewer=None);assert Catalogue([old,p]).view(NOW,NOW)==(old,)
def test_approval_requires_evidence_and_owner():
    with pytest.raises(ValueError):edge(reviewer=None)
def test_empty_period():
    with pytest.raises(ValueError):edge(until='2026-01-01')
def test_end_exclusive():assert not Catalogue([edge(until='2026-12-02')]).view(NOW,NOW)
def test_future_record_not_visible():assert not Catalogue([edge(recorded='2027-01-01')]).view(NOW,NOW)
def test_conflict_same_recorded():
    with pytest.raises(ValueError):Catalogue([edge(),edge(status='withdrawn')]).view(NOW,NOW)
def test_exact_only_transitive():
    g=Catalogue([edge('A','exact','B'),edge('B','exact','C'),edge('C','close','D')]);assert g.exact_component('A',NOW,NOW)==['A','B','C'];assert g.exact_component('D',NOW,NOW)==['D']
@pytest.mark.parametrize('r',['broader','path'])
def test_cycle(r):
    with pytest.raises(ValueError):Catalogue([edge('A',r,'B'),edge('B',r,'A')]).validate_hierarchy(NOW,NOW)
def test_dag():Catalogue([edge('A','broader','B'),edge('A','broader','C'),edge('C','broader','B')]).validate_hierarchy(NOW,NOW)
@pytest.fixture(scope='module')
def fixture():
    f=json.loads((Path(__file__).parent/'fixture.json').read_text());return f,HybridMatcher(f['catalogue'],f['training'])
def test_unknown_vocabulary(fixture):
    _,m=fixture;assert m.match('zxqv fjjqp')['proposal'] is None
def test_high_threshold(fixture):
    _,m=fixture;assert m.match('gross net wages',threshold=1)['proposal'] is None
def test_threshold_and_margin(fixture):
    _,m=fixture;assert m.match('gross net wages',margin=2)['proposal'] is None
def test_score_is_not_authority(fixture):
    _,m=fixture;out=m.match('gross net payroll deductions');assert out['route'] in {'PROPOSE_TO_ANALYST','QUEUE'};assert 'approved' not in out
@pytest.mark.parametrize('kwargs',[{'weight':-1},{'threshold':1.1},{'margin':-0.1}])
def test_bad_settings(fixture,kwargs):
    _,m=fixture
    with pytest.raises(ValueError):m.match('payroll',**kwargs)
def test_metrics_regression(fixture):
    f,m=fixture;l=evaluate(m,f['evaluation'],weight=0);h=evaluate(m,f['evaluation']);assert (l['proposed'],l['correct_proposals'],l['unsafe_unknown_proposals'])==(3,3,0);assert (h['proposed'],h['correct_proposals'],h['unsafe_unknown_proposals'])==(12,10,2);assert h['recall_at_3']==pytest.approx(10/11)
def test_no_proposals_precision_undefined(fixture):
    f,m=fixture;r=evaluate(m,f['evaluation'],threshold=1);assert r['precision'] is None

def sample(**kw):
    s=dict(person='E1',skill='s',rubric='v1',assessor_a='a',assessor_b='b',score_a=3,score_b=2,observed=NOW,artefact='work',consented=True);s.update(kw);return WorkSample(**s)
def test_sample_uses_conservative_level():assert review_sample(sample())['level']==2
def test_sample_no_consent():assert review_sample(sample(consented=False))['state']=='WITHHELD'
@pytest.mark.parametrize('kw',[{'accommodation':False},{'assessor_a':'b'},{'assessor_a':''},{'rubric':''},{'artefact':''}])
def test_sample_review(kw):assert review_sample(sample(**kw))['state']=='REVIEW'
def test_sample_disagreement():assert review_sample(sample(score_a=4,score_b=1))=={'state':'ADJUDICATE','level':None}
def test_sample_invalid_level():
    with pytest.raises(ValueError):sample(score_a=0)
def test_kappa_agreement():assert weighted_kappa([1,2,3,4],[1,2,3,4])==1
def test_kappa_degenerate():assert weighted_kappa([2,2],[2,2]) is None
def test_kappa_different_length():
    with pytest.raises(ValueError):weighted_kappa([1],[1,2])
def test_kappa_inverted():assert weighted_kappa([1,4],[4,1])==-1
C=[Course('a','x',2,4),Course('b','x',3,8,(('x',2),)),Course('c','y',3,6,(('x',3),)),Course('d','y',3,20)]
def test_shortest_path():
    result=development_path('E','E',{'x':1},{'y':3},C,20);assert result['hours']==18;assert result['courses']==['a','b','c'];assert result['verified_after']=={'x':1}
def test_not_a_write():
    known={'x':1};result=development_path('E','E',known,{'y':3},C,20);assert known=={'x':1};assert result['planned_levels']['y']==3
def test_no_permission():
    with pytest.raises(PermissionError):development_path('manager','E',{}, {'y':3},C,20)
def test_insufficient_budget():assert development_path('E','E',{}, {'y':3},C,10)['state']=='NO_PATH_WITHIN_BUDGET'
def test_achieved_goal():assert development_path('E','E',{'y':3},{'y':3},C,0)['hours']==0
def test_unavailable_course():assert development_path('E','E',{}, {'y':3},[Course('x','y',3,1,available=False)],20)['state']=='NO_PATH_WITHIN_BUDGET'
def test_bad_cost():
    with pytest.raises(ValueError):development_path('E','E',{}, {'y':3},[Course('x','y',3,0)],20)
def test_role_count():assert role_coverage({'r':2,'s':1},{'r':1,'s':2})=={'covered_roles':1,'roles':2,'gap_by_role':{'r':1,'s':0}}
def test_role_count_incomplete():
    with pytest.raises(ValueError):role_coverage({'r':2},{'s':1})
