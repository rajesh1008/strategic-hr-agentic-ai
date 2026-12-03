from payroll_rules import *
import pytest
from dataclasses import replace
W=date(2026,11,30); K=CHECK
@pytest.mark.parametrize('category,basis,pay', [('executive','salary','684'),('administrative','salary','684'),('learned_professional','fee','684'),('creative_professional','salary','684'),('computer','hourly','27.63'),('computer','salary','684')])
def test_candidate(category,basis,pay):
    assert exemption_screen(category,basis,D(pay),dict.fromkeys(DUTIES[category],True),W,K,white_collar=True,attested=True)=='candidate_for_human_review'
@pytest.mark.parametrize('category',list(DUTIES))
def test_missing_duties(category):
    assert exemption_screen(category,'salary',D(999),{},W,K,white_collar=True,attested=True)=='review_required'
@pytest.mark.parametrize('basis,pay',[('hourly','27.62'),('salary','683.99'),('piece','999')])
def test_computer_fail(basis,pay):
    assert exemption_screen('computer',basis,D(pay),dict.fromkeys(DUTIES['computer'],True),W,K,white_collar=True,attested=True)=='review_required'
def test_unattested():
    assert exemption_screen('executive','salary',D(999),dict.fromkeys(DUTIES['executive'],True),W,K,white_collar=True,attested=False)=='review_required'
@pytest.mark.parametrize('work,known',[(date(2026,5,14),K),(date(2026,12,3),date(2026,12,3)),(W,date(2026,12,1))])
def test_dates(work,known):
    with pytest.raises(ReviewRequired):select(RULES,'eap_salary','US-federal',work,known)
@pytest.mark.parametrize('r',[replace(RULES[0],approved=False),replace(RULES[0],synthetic=True)])
def test_reject_unapproved(r):
    with pytest.raises(ReviewRequired):select([r],r.key,r.jurisdiction,W,K)
def test_overlap():
    with pytest.raises(ReviewRequired):select([RULES[0],RULES[0]],'eap_salary','US-federal',W,K)
def test_weekly():
    r=weekly_pay(D(46),D(20),D(92),D(46),floor=D(15),work_date=W,known_date=K,attested=True)
    assert r['straight']==1058 and r['premium']==69 and r['gross']==1127
@pytest.mark.parametrize('hours,expected', [('40','800'),('39','780'),('41','830')])
def test_hours(hours,expected):
    assert weekly_pay(D(hours),D(20),D(0),D(0),floor=D(15),work_date=W,known_date=K,attested=True)['gross']==D(expected)
@pytest.mark.parametrize('hours,rate,floor,attested',[('0','20','15',True),('46','14','15',True),('46','20','0',True),('46','20','15',False),('-1','20','15',True)])
def test_weekly_denied(hours,rate,floor,attested):
    with pytest.raises(ReviewRequired):weekly_pay(D(hours),D(rate),D(0),D(0),floor=D(floor),work_date=W,known_date=K,attested=attested)
def test_india():
    assert india_daily(D(10),D(8),D(150),floor=D(120),work_date=W,known_date=K,attested=True)=={'ordinary':D(1200),'overtime':D(600),'gross':D(1800)}
def test_india_unknown_floor():
    with pytest.raises(ReviewRequired):india_daily(D(10),D(8),D(150),floor=D(0),work_date=W,known_date=K,attested=True)
@pytest.mark.parametrize('month,expected',[(1,200),(2,300),(3,200),(11,200)])
def test_pt(month,expected):
    assert karnataka_pt(date(2026,month,1),K,liable=True,attested=True)==D(expected)
def test_pt_eligibility():
    with pytest.raises(ReviewRequired):karnataka_pt(W,K,liable=None,attested=True)
def test_pt_nonliable():
    assert karnataka_pt(W,K,liable=False,attested=True)==0
def test_correction():
    a=correction('synthetic-01',D(1000),D(1127),'old','new'); assert a['delta']=='127.00' and a['state']=='proposal_only';assert a==correction('synthetic-01',D(1000),D(1127),'old','new');assert a!=correction('synthetic-01',D(1000),D(1127),'old','new2')
