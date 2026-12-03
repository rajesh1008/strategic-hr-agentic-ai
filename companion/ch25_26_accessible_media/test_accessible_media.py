import json
from pathlib import Path
import pytest
from media_gate import Session,evaluate,distance

def session(purpose='service',channel='voice'):
    s=Session('t','u',purpose,'en','n1');s.choose(channel,True,'n1');return s

def offer(s,**kw):
    d=dict(tenant='t',subject='u',epoch=s.epoch,channel=s.channel,language='en',segments=[{'text':'show leave','confidence':.95}]);d.update(kw);return s.offer(**d)

def confirm(s,r,**kw):
    d=dict(tenant='t',subject='u',epoch=s.epoch,exact_text=r['preview'],affirmative=True);d.update(kw);return s.confirm(r['token'],**d)

@pytest.mark.parametrize('channel,affirm,version',[('voice',False,'n1'),('voice',True,'n0'),('text',True,'n1'),('document',None,'n1'),('video',True,'n1')])
def test_capture_denied(channel,affirm,version):
    s=Session('t','u','service','en','n1');assert s.choose(channel,affirm,version)=='text-or-human';assert offer(s)['route']=='text-or-human'
@pytest.mark.parametrize('kw',[{'tenant':'x'},{'subject':'x'},{'epoch':0},{'channel':'document'},{'segments':[]},{'segments':[{'text':'x','confidence':float('nan')}]},{'segments':[{'text':'x','confidence':1.1}]},{'segments':[{'text':'x','confidence':True}]},{'segments':[{'text':'x','confidence':.84}]},{'segments':[{'text':'x','confidence':.95,'emotion':'happy'}]},{'segments':[{'text':'','confidence':.99}]},{'segments':[{'text':'x'*501,'confidence':.99}]},{'segments':'text'}])
def test_bad_offer(kw): assert offer(session(),**kw)['route']=='text-or-human'
@pytest.mark.parametrize('kind',['write','mixed','score','unknown'])
def test_intent_boundary(kind): assert offer(session(),request_kind=kind)['route']=='human'
@pytest.mark.parametrize('kw',[{'language':'es'},{'language':'xx'}])
def test_language(kw): assert offer(session(),**kw)['route']=='interpreter'
@pytest.mark.parametrize('purpose,channel,route',[('service','voice','read-only'),('service','document','read-only'),('interview_notes','voice','human-note-review')])
def test_confirm(purpose,channel,route):
    s=session(purpose,channel);r=offer(s);assert confirm(s,r)=={'route':route,'text':'show leave','dispatch':False};assert confirm(s,r)['route']=='text-or-human'
@pytest.mark.parametrize('kw',[{'tenant':'x'},{'subject':'x'},{'epoch':0},{'exact_text':'changed'},{'affirmative':False}])
def test_invalid_confirmation(kw):
    s=session();r=offer(s);assert confirm(s,r,**kw)['route']=='text-or-human'
def test_withdraw():
    s=session();r=offer(s);s.withdraw();assert not s.pending;assert confirm(s,r)['route']=='text-or-human'
def test_reconsent_invalidates():
    s=session();r=offer(s);s.choose('voice',True,'n1');assert confirm(s,r)['route']=='text-or-human'
def test_replace_preview():
    s=session();r=offer(s);offer(s,segments=[{'text':'different','confidence':.99}]);assert confirm(s,r)['route']=='text-or-human'
@pytest.mark.parametrize('a,b,n',[('abc','ac',1),('abc','axc',1),('','abc',3),('abc','abc',0)])
def test_distance(a,b,n): assert distance(a,b)==n

def test_frozen_failure():
    r=evaluate(json.loads(Path(__file__).with_name('fixture.json').read_text()));assert r['release_gate']=='FAIL';assert sum(x['critical_preview_errors'] for x in r['by_language'].values())==3;assert len(r['cases'])==12

def test_confidence_not_truth():
    s=session();r=offer(s,segments=[{'text':'cancel my leave','confidence':.99}]);assert r['route']=='confirm';assert confirm(s,r)['dispatch'] is False
