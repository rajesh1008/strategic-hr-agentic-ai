from india_reconcile import *
w=date(2026,11,30); k=CHECK
base=wage_base(D(20000),D(40000),classification_reviewed=True)
a=Liability('synthetic-a','PF','2026-11','v1',D(3000)); b=Liability('synthetic-b','PF','2026-11','v1',D(2160)); c=Liability('synthetic-a','PF','2026-11','v1',D(2900)); d=Liability('synthetic-b','PF','2026-11','v1',D(2260))
print(json.dumps({'label':'synthetic arithmetic only','wage_base':base,'pf':pf_candidate(base,w,k,ordinary_member_reviewed=True,pension_member_reviewed=True),'esi_continuing':esi_candidate(D(23000),w,k,coverage_reviewed=True,employee_share_exempt=False,rates_reviewed=True),'tax_plan':withholding_plan(D(60000),D(40000),3,tax_estimate_reviewed=True),'gratuity':gratuity_candidate(base,7,7,eligible_reviewed=True,monthly_26_day_basis_reviewed=True,cap_reviewed=True),'offsetting_errors':reconcile([a,b],[c,d])},default=str,indent=2))
