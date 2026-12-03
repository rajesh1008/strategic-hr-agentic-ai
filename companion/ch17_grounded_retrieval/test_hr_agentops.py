from hr_agentops import *
import pytest

def e(i,outcome='answered',latency=500):return Event(str(i),outcome,latency,100,20)
@pytest.mark.parametrize('outcome,latency,want',[('answered',2000,True),('answered',2001,False),('safe_refusal',500,True),('unsafe',1,False),('timeout',1,False),('unavailable',1,False)])
def test_good(outcome,latency,want):assert good(e(1,outcome,latency))==want
def test_burn():
    s=summary([e(i) for i in range(98)]+[e(98,'timeout'),e(99,'unsafe')]);assert s['sli']==Fraction(98,100) and s['burn']==20 and s['unsafe']==1
    assert s['model_cost_usd']==Fraction(36,1000)
def test_empty():assert summary([])['burn'] is None
def test_duplicate():assert summary([e(1),e(1)])['n']==1
def test_collision():
    with pytest.raises(ValueError):summary([e(1),e(1,'unsafe')])
def test_alert():
    s=summary([e(i,'timeout' if i==0 else 'answered') for i in range(50)]);assert alert(s,s,14.4)=='page';assert alert(s,summary([]),14.4)=='insufficient_data';assert alert(s,summary([e(i) for i in range(50)]),14.4)=='no_page'
def test_otel():
    t=LabTelemetry();v=e('PRIVATE_EMPLOYEE','unsafe');t.observe(v);t.observe(v)
    spans=t.exporter.get_finished_spans();assert len(spans)==2;child,root=spans;assert child.parent.span_id==root.context.span_id and child.context.trace_id==root.context.trace_id
    assert root.status.status_code==trace.StatusCode.ERROR;assert 'PRIVATE_EMPLOYEE' not in str([s.attributes for s in spans]);data=t.reader.get_metrics_data();metrics=[m for r in data.resource_metrics for scope in r.scope_metrics for m in scope.metrics];assert {m.name for m in metrics}=={'hr.requests','hr.duration','hr.model.tokens'};assert next(m for m in metrics if m.name=='hr.requests').data.data_points[0].value==1;t.close()
