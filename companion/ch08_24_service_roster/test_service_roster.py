import pytest
from service_roster import *

def test_roster():
    r=demo()['roster']; assert r['status']=='proposal' and r['cost']==535 and r['coverage']==(4,5,4) and not r['dispatch']

def test_surge(): assert demo()['surge']['status']=='infeasible'
@pytest.mark.parametrize('d,t,c,p', [([],[(1,)],[1],[1]),([1],[(2,)],[1],[1]),([1],[(1,)],[True],[1]),([1],[(1,)],[1],[-1]),([1],[(1,)],[1000000],[1]),([1],[(1,1)],[1],[1])])
def test_bad_plan(d,t,c,p):
    with pytest.raises(ValueError): plan(d,t,c,p)

def test_zero(): assert plan([0],[(1,)],[1],[1])['counts']==(0,)
def test_fall_back(): assert demo()['attendance']['attested_minutes']==60
def test_empty(): assert attendance([],0)['review']
def test_repeat():
    x=('x','2026-01-01T00:00+00:00','2026-01-01T01:00+00:00'); assert attendance([x,x],60)['attested_minutes']==60
@pytest.mark.parametrize('rows', [[('x','2026-01-01T00:00','2026-01-01T01:00')],[('x','2026-01-01T01:00+00:00','2026-01-01T00:00+00:00')],[('x','2026-01-01T00:00+00:00','2026-01-01T01:00+00:00'),('y','2026-01-01T00:30+00:00','2026-01-01T01:30+00:00')],[('x','2026-01-01T00:00+00:00','2026-01-01T01:00+00:00'),('x','2026-01-01T00:00+00:00','2026-01-01T02:00+00:00')]])
def test_bad_attendance(rows):
    with pytest.raises(ValueError): attendance(rows,60)
def test_service(): assert demo()['service']=={'intake':5,'good':2,'bad':2,'pending':1,'closed':3,'sli':.5}
def test_no_mature(): assert service([Case('x',5)],10)['sli'] is None
def test_boundary(): assert service([Case('x',0,15)],15)['good']==1
def test_no_human(): assert service([Case('x',0,resolved=1)],15)['bad']==1
@pytest.mark.parametrize('rows',[[Case('x',0),Case('x',0)],[Case('x',31)],[Case('x',5,4)],[Case('x',0,31)]])
def test_bad_service(rows):
    with pytest.raises(ValueError): service(rows,30)
@pytest.mark.parametrize('kind,expected',[('grievance','restricted_human'),('safety','restricted_human'),('policy','read_only'),('unknown','human_triage')])
def test_route(kind,expected): assert route(kind)=={'queue':expected,'dispatch':False}
