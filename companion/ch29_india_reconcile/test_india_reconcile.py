import pytest
from datetime import date
from decimal import Decimal as D
from india_reconcile import *
W=date(2026,11,30); K=date(2026,12,2)
@pytest.mark.parametrize('a,b,result',[('20000','40000','30000'),('30000','10000','30000'),('0','10000','5000'),('20000','20000','20000')])
def test_wages(a,b,result): assert wage_base(D(a),D(b),classification_reviewed=True)==D(result)
def test_missing_classification():
    with pytest.raises(Review): wage_base(D(1),D(1),classification_reviewed=False)
@pytest.mark.parametrize('x',[D('-1'),D('NaN'),D('Infinity')])
def test_bad_amount(x):
    with pytest.raises(Review): wage_base(x,D(1),classification_reviewed=True)
@pytest.mark.parametrize('w,base,ee,eps',[('30000','25000','3000','2082.50'),('18000','18000','2160','1499.40'),('0','0','0','0')])
def test_pf(w,base,ee,eps):
    p=pf_candidate(D(w),W,K,ordinary_member_reviewed=True,pension_member_reviewed=True);assert (p['base'],p['employee_pf'],p['employer_eps'])==tuple(map(D,(base,ee,eps)));assert p['employer_pf']+p['employer_eps']==p['employee_pf']
def test_nonpension(): assert pf_candidate(D(18000),W,K,ordinary_member_reviewed=True,pension_member_reviewed=False)['employer_eps']==0
@pytest.mark.parametrize('w,k',[(date(2026,9,30),K),(W,date(2026,11,1)),(W,date(2026,12,3))])
def test_snapshot(w,k):
    with pytest.raises(Review): pf_candidate(D(18000),w,k,ordinary_member_reviewed=True,pension_member_reviewed=True)
def test_no_membership():
    with pytest.raises(Review): pf_candidate(D(18000),W,K,ordinary_member_reviewed=False,pension_member_reviewed=True)
@pytest.mark.parametrize('w,ex,ee,er',[('18000',False,'135','585'),('23000',False,'172.50','747.50'),('18000',True,'0','585')])
def test_esi(w,ex,ee,er):
    x=esi_candidate(D(w),W,K,coverage_reviewed=True,employee_share_exempt=ex,rates_reviewed=True);assert (x['employee_esi'],x['employer_esi'])==(D(ee),D(er))
def test_esi_block():
    with pytest.raises(Review): esi_candidate(D(18000),W,K,coverage_reviewed=False,employee_share_exempt=False,rates_reviewed=True)
@pytest.mark.parametrize('p,s,y',[(date(2026,3,31),'1961:s192',2025),(date(2026,4,1),'2025:s392(1)',2026),(W,'2025:s392(1)',2026)])
def test_tds_transition(p,s,y): assert salary_tds_section(p)==s and tax_year(p)==y
@pytest.mark.parametrize('total,prior,n',[('60000','40000',3),('100','0',3),('0','0',1)])
def test_plan(total,prior,n): assert sum(withholding_plan(D(total),D(prior),n,tax_estimate_reviewed=True))==D(total)-D(prior)
def test_overwithholding():
    with pytest.raises(Review): withholding_plan(D(1),D(2),1,tax_estimate_reviewed=True)
@pytest.mark.parametrize('months,result',[(6,'121153.85'),(7,'138461.54')])
def test_gratuity(months,result): assert gratuity_candidate(D(30000),7,months,eligible_reviewed=True,monthly_26_day_basis_reviewed=True,cap_reviewed=True)==D(result)
def test_gratuity_cap(): assert gratuity_candidate(D(1000000),30,0,eligible_reviewed=True,monthly_26_day_basis_reviewed=True,cap_reviewed=True)==D(2000000)
def test_gratuity_review():
    with pytest.raises(Review): gratuity_candidate(D(30000),7,6,eligible_reviewed=False,monthly_26_day_basis_reviewed=True,cap_reviewed=True)
a=Liability('synthetic-a','PF','2026-11','v1',D(3000)); b=Liability('synthetic-b','PF','2026-11','v1',D(2160))
def test_match(): assert reconcile([a,b],[b,a])['state']=='matched_not_authorised'
def test_net_zero_not_match():
    c=Liability('synthetic-a','PF','2026-11','v1',D(2900)); d=Liability('synthetic-b','PF','2026-11','v1',D(2260)); assert len(reconcile([a,b],[c,d])['differences'])==2
def test_missing(): assert len(reconcile([a,b],[a])['differences'])==1
def test_duplicate():
    with pytest.raises(Review): reconcile([a,a],[a])
def test_digest_order(): assert reconcile([a,b],[a,b])['digest']==reconcile([b,a],[b,a])['digest']
