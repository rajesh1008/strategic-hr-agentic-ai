"""Restricted offline India payroll reconciliation lab; never a filing engine."""
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP
import hashlib, json

CHECK=date(2026,12,2)
class Review(ValueError): pass

def amt(x):
    if not isinstance(x,D) or not x.is_finite() or x<0: raise Review('invalid amount')
    return x

def money(x): return x.quantize(D('.01'),rounding=ROUND_HALF_UP)

def snapshot(work,known):
    if not (date(2026,10,25)<=work<=known<=CHECK): raise Review('outside reviewed FAQ snapshot')

def wage_base(included, threshold_allowances, *, classification_reviewed):
    """Only two classified cash buckets; other components excluded from this lab."""
    if classification_reviewed is not True: raise Review('unclassified component')
    amt(included);amt(threshold_allowances)
    total=included+threshold_allowances
    return money(included+max(D(0),threshold_allowances-total/D(2)))

def pf_candidate(wages,work,known,*,ordinary_member_reviewed,pension_member_reviewed):
    snapshot(work,known);amt(wages)
    if ordinary_member_reviewed is not True or type(pension_member_reviewed) is not bool: raise Review('membership/exception review required')
    base=min(wages,D(25000)); employee=money(base*D('.12')); employer=employee
    pension=money(base*D('.0833')) if pension_member_reviewed else D('0.00')
    return {'base':base,'employee_pf':employee,'employer_pf':employer-pension,'employer_eps':pension,'state':'estimate_only'}

def esi_candidate(wages,work,known,*,coverage_reviewed,employee_share_exempt,rates_reviewed):
    snapshot(work,known);amt(wages)
    if coverage_reviewed is not True or rates_reviewed is not True or type(employee_share_exempt) is not bool: raise Review('ESI eligibility or rate review required')
    # Historical agency guide rates, independently supplied/approved in real life; this is arithmetic only.
    return {'employee_esi':D('0.00') if employee_share_exempt else money(wages*D('.0075')),'employer_esi':money(wages*D('.0325')),'state':'estimate_only'}

def salary_tds_section(paid_on):
    if not isinstance(paid_on,date) or not date(2025,4,1)<=paid_on<=CHECK: raise Review('outside reviewed transition')
    return '1961:s192' if paid_on<date(2026,4,1) else '2025:s392(1)'

def tax_year(paid_on):
    salary_tds_section(paid_on)
    return paid_on.year if paid_on.month>=4 else paid_on.year-1

def withholding_plan(annual_tax,already_withheld,remaining_payments,*,tax_estimate_reviewed):
    amt(annual_tax);amt(already_withheld)
    if tax_estimate_reviewed is not True or type(remaining_payments) is not int or remaining_payments<1: raise Review('tax forecast missing')
    if already_withheld>annual_tax: raise Review('over-withholding review, no automatic refund')
    remainder=money(annual_tax-already_withheld)
    instalment=(remainder/D(remaining_payments)).quantize(D('.01'),rounding='ROUND_DOWN')
    return [instalment]*(remaining_payments-1)+[remainder-instalment*(remaining_payments-1)]

def gratuity_candidate(last_wages,complete_years,extra_months,*,eligible_reviewed,monthly_26_day_basis_reviewed,cap_reviewed):
    amt(last_wages)
    if any(x is not True for x in (eligible_reviewed,monthly_26_day_basis_reviewed,cap_reviewed)): raise Review('gratuity conditions unresolved')
    if type(complete_years) is not int or complete_years<0 or type(extra_months) is not int or not 0<=extra_months<=11: raise Review('service evidence invalid')
    # Restricted whole-month example, no special service types, exact dates still required in production.
    years=complete_years+int(extra_months>6)
    return money(min(D(2000000),last_wages*D(15)*years/D(26)))

@dataclass(frozen=True)
class Liability:
    employee:str; scheme:str; period:str; rule_version:str; amount:D
    def key(self): return (self.employee,self.scheme,self.period,self.rule_version)

def reconcile(expected,readback):
    def index(rows):
        out={}
        for r in rows:
            if not all(r.key()) or r.key() in out: raise Review('missing/duplicate liability key')
            amt(r.amount);out[r.key()]=money(r.amount)
        return out
    a,b=index(expected),index(readback)
    diffs=[{'key':k,'expected':str(a[k]) if k in a else None,'readback':str(b[k]) if k in b else None} for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
    payload={'state':'review_required' if diffs else 'matched_not_authorised','differences':diffs,'expected':[(k,str(v)) for k,v in sorted(a.items())],'readback':[(k,str(v)) for k,v in sorted(b.items())]}
    payload['digest']=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return payload
