from dataclasses import replace
import pytest
from hris_contract import *

@pytest.fixture
def mirror(tmp_path):
    m=Mirror(tmp_path/'db','T1','workday');yield m;m.close()

def row(**kw):return mock_row('workday',**kw)
def grant(**kw):return replace(ReadGrant('T1','E1','employee-self-service',7,120),**kw)
def load(m,rows=None):return m.apply('p1','initial','c1',rows or [row()],True)
def context(m,g=None,subject='E1',asof='2026-12-02',now=100,epoch=7):return m.context(g or grant(),subject,asof,now,epoch)
@pytest.mark.parametrize('source',list(ALIASES))
def test_normalize(source):assert normalize(source,mock_row(source),'T1')['subject']=='E1'
@pytest.mark.parametrize('kw',[{'tenant':'T2'},{'version':True},{'version':0},{'start':'bad'},{'end':'2025-01-01'},{'state':'unknown'},{'subject':''}])
def test_invalid(kw):
    with pytest.raises(Reject):normalize('workday',row(**kw),'T1')
@pytest.mark.parametrize('change',['add','remove'])
def test_drift(change):
    r=row();r.update({'salary':100}) if change=='add' else r.pop('worker_ref')
    with pytest.raises(Reject):normalize('workday',r,'T1')
def test_projection(mirror):
    load(mirror);assert context(mirror)=={'jurisdiction':'GB','policy_group':'standard','as_of':'2026-12-02'}
def test_partial(mirror):
    mirror.apply('p1','initial','c1',[row()],False)
    with pytest.raises(Reject,match='incomplete'):context(mirror)
    mirror.apply('p2','c1','c2',[],True);assert context(mirror)['jurisdiction']=='GB'
def test_replay(mirror):
    load(mirror);assert load(mirror)=='replayed';assert mirror.status()==('c1',1,1)
def test_collision(mirror):
    load(mirror)
    with pytest.raises(Reject,match='collision'):mirror.apply('p1','initial','c1',[row(group='changed')],True)
def test_stale_cursor(mirror):
    load(mirror)
    with pytest.raises(Reject,match='cursor'):mirror.apply('p2','initial','c2',[row(version=2)],True)
def test_precommit(mirror):
    with pytest.raises(RuntimeError):mirror.apply('p1','initial','c1',[row()],True,True)
    assert mirror.status()==('initial',0,0);assert load(mirror)=='committed'
def test_revision(mirror):
    load(mirror);mirror.apply('p2','c1','c2',[row(version=2,group='new')],True);assert context(mirror)['policy_group']=='new'
    with pytest.raises(Reject,match='stale row'):mirror.apply('p3','c2','c3',[row()],True)
def test_revision_collision(mirror):
    load(mirror)
    with pytest.raises(Reject,match='version collision'):mirror.apply('p2','c1','c2',[row(group='changed')],True)
@pytest.mark.parametrize('kw',[{'tenant':'T2'},{'subject':'E2'},{'purpose':'payroll'},{'epoch':6},{'expires':100}])
def test_grant(mirror,kw):
    load(mirror)
    with pytest.raises(Reject):context(mirror,grant(**kw))
def test_overlap(mirror):
    load(mirror,[row(),row(start='2026-10-01')]);
    with pytest.raises(Reject,match='overlapping'):context(mirror)
def test_inactive(mirror):
    load(mirror,[row(state='inactive')]);
    with pytest.raises(Reject):context(mirror)
def test_end_exclusive(mirror):
    load(mirror)
    with pytest.raises(Reject):context(mirror,asof='2027-01-01')
def test_ticket_not_authority(tmp_path):
    m=Mirror(tmp_path/'db','T1','servicenow');m.apply('p1','initial','c1',[mock_row('servicenow')],True)
    with pytest.raises(Reject,match='not authoritative'):context(m)
    m.close()
def test_restart(tmp_path):
    p=tmp_path/'db';m=Mirror(p,'T1','workday');load(m);m.close();m=Mirror(p,'T1','workday');assert context(m)['jurisdiction']=='GB';assert load(m)=='replayed';m.close()
def test_proposal(mirror):
    load(mirror);p=proposal(context(mirror),{'type':'review-policy-group','reason_code':'employee-dispute'});assert p['status']=='review-required' and p['dispatch_authorised'] is False
@pytest.mark.parametrize('req',[{'type':'payroll-write','reason_code':'employee-dispute'},{'type':'review-policy-group','reason_code':'employee-dispute','approved':True},{'type':'review-policy-group','reason_code':'free text'}])
def test_forbidden_proposal(mirror,req):
    load(mirror)
    with pytest.raises(Reject):proposal(context(mirror),req)
def test_tenant_partition(tmp_path):
    p=tmp_path/'db';a=Mirror(p,'T1','workday');b=Mirror(p,'T2','workday');load(a);assert b.status()==('initial',0,0);a.close();b.close()
