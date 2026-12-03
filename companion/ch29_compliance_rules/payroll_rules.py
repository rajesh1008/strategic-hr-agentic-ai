"""Restricted, synthetic payroll teaching lab. No execution authority or legal determination."""
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP
import hashlib, json

class ReviewRequired(ValueError): pass

def money(x):
    return x.quantize(D('.01'), rounding=ROUND_HALF_UP)

def nonnegative(*xs):
    if any(not isinstance(x,D) or not x.is_finite() or x<0 for x in xs):
        raise ReviewRequired('invalid numeric evidence')

@dataclass(frozen=True)
class Rule:
    key:str; jurisdiction:str; start:date; end:date; recorded:date
    value:D; unit:str; source:str; approved:bool=True; synthetic:bool=False

# Narrow verified snapshots, not a continuously maintained legal database.
CHECK=date(2026,12,2)
RULES=(Rule('eap_salary','US-federal',date(2026,5,15),CHECK,CHECK,D('684'),'USD/week','R-680'),
       Rule('computer_hourly','US-federal',date(2026,5,15),CHECK,CHECK,D('27.63'),'USD/hour','R-681'),
       Rule('weekly_ot','US-federal',date(2026,5,15),CHECK,CHECK,D('40'),'hours/week','R-682'),
       Rule('daily_ot_multiple','IN-code',date(2025,11,21),CHECK,CHECK,D('2'),'multiple','R-683; R-684'),
       Rule('pt_regular','IN-KA',date(2025,4,1),CHECK,CHECK,D('200'),'INR/month','R-685'),
       Rule('pt_feb','IN-KA',date(2025,4,1),CHECK,CHECK,D('300'),'INR/month','R-685'))

def select(rules,key,jurisdiction,work_date,known_date,allow_synthetic=False):
    hits=[r for r in rules if r.key==key and r.jurisdiction==jurisdiction and r.start<=work_date<=r.end and r.recorded<=known_date]
    if not hits: raise ReviewRequired('no applicable dated rule')
    if len(hits)!=1: raise ReviewRequired('overlapping rule versions')
    r=hits[0]
    if not r.approved or (r.synthetic and not allow_synthetic): raise ReviewRequired('unapproved or synthetic rule')
    return r

DUTIES={'executive':('management','two_fte','personnel_influence'),
        'administrative':('business_operations','significant_discretion'),
        'learned_professional':('advanced_knowledge','science_or_learning','specialised_instruction'),
        'creative_professional':('creative_primary_duty',),
        'computer':('qualifying_computer_primary_duty',)}

def exemption_screen(category, basis, pay, evidence, work_date, known_date, *, white_collar, attested, rules=RULES):
    nonnegative(pay)
    if category not in DUTIES or not attested or white_collar is not True:
        return 'review_required'
    if any(evidence.get(k) is not True for k in DUTIES[category]): return 'review_required'
    if category=='computer' and basis=='hourly': key='computer_hourly'
    elif basis=='salary' or (basis=='fee' and category!='executive'): key='eap_salary'
    else: return 'review_required'
    threshold=select(rules,key,'US-federal',work_date,known_date).value
    return 'candidate_for_human_review' if pay>=threshold else 'review_required'

def weekly_pay(hours, rate, included_bonus, shift_pay, *, floor, work_date, known_date, attested, rules=RULES):
    nonnegative(hours,rate,included_bonus,shift_pay,floor)
    if not attested or not hours or not floor: raise ReviewRequired('hours and applicable wage floor require attestation')
    if rate<floor: raise ReviewRequired('base-rate floor exception; review full pay facts')
    cut=select(rules,'weekly_ot','US-federal',work_date,known_date).value
    straight=hours*rate+included_bonus+shift_pay
    regular=straight/hours
    premium=money(max(D(0),hours-cut)*regular/D(2))
    return {'straight':money(straight),'regular_rate_unrounded':str(regular),'premium':premium,'gross':money(straight+premium)}

def india_daily(hours,normal_hours,normal_rate,*,floor,work_date,known_date,attested,rules=RULES):
    nonnegative(hours,normal_hours,normal_rate,floor)
    if not attested or not normal_hours or not floor or normal_rate<floor: raise ReviewRequired('local hours/rate applicability or floor unresolved')
    m=select(rules,'daily_ot_multiple','IN-code',work_date,known_date).value
    extra=max(D(0),hours-normal_hours); base=min(hours,normal_hours)*normal_rate
    return {'ordinary':money(base),'overtime':money(extra*normal_rate*m),'gross':money(base+extra*normal_rate*m)}

def karnataka_pt(work_date,known_date,*,liable,attested,rules=RULES):
    if not attested or liable not in (True,False) or type(liable) is not bool: raise ReviewRequired('eligibility unresolved')
    r=select(rules,'pt_feb' if work_date.month==2 else 'pt_regular','IN-KA',work_date,known_date)
    return r.value if liable else D(0)

def correction(case_id, old_gross, new_gross, old_rule_digest, new_rule_digest):
    nonnegative(old_gross,new_gross)
    if not all((case_id,old_rule_digest,new_rule_digest)): raise ReviewRequired('missing provenance')
    payload={'case_id':case_id,'old':str(money(old_gross)),'new':str(money(new_gross)),
             'delta':str(money(new_gross-old_gross)),'old_rule':old_rule_digest,'new_rule':new_rule_digest,'state':'proposal_only'}
    payload['digest']=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return payload
