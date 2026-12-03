"""Hartwell synthetic aggregate workforce pilot; no personal data or actual decisions."""
import hashlib, importlib.util, json, math, sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
work=module('flagship3_prior_workload','ch33_manager_work/workload.py')
econ=module('flagship3_prior_economics','ch13_34_platform_economics/lab.py')

def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def nat(n):
    if type(n) is not int or n<0: raise ValueError('nonnegative integer required')
    return n
# New planning subcase, not a revision of another Hartwell population or baseline.
FIXTURE={'tenant':'hartwell-demo','period':'pilot-quarter','volume':12000,'baseline_min':12,'handle_min':3,'review_min':2,'exception_min':15,'exceptions':600,'productive_hours_per_fte':360,'cash_hours':0,'rate':30,'run_cost':6000,'transition_cost':12000,'worker_share':25,'reports':14,'manager':{'week_hours':45,'fixed_hours':27.225,'per_report_hours':.9,'handoff_hours_per_report':.9/14,'check_hours':.765,'coaching_new_hours':.81,'proposals_per_report':5,'p_flag':.15,'flag_minutes_median':10,'flag_minutes_sigma':.5,'clean_seconds':8,'approval_budget_hours':2.7},'allocation':{'learning':400,'service_backlog':650,'quality_improvement':200}}

def plan(f):
    if set(f)!=set(FIXTURE) or f['tenant']!='hartwell-demo' or f['period']!='pilot-quarter': raise ValueError('scope or schema')
    for k in set(f)-{'tenant','period','allocation','manager'}: nat(f[k])
    if not f['volume'] or not f['productive_hours_per_fte'] or f['reports']>100: raise ValueError('invalid denominator or span')
    if set(f['manager'])!=set(FIXTURE['manager']): raise ValueError('manager schema')
    m=f['manager']
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in m.values()) or m['p_flag']>1 or not m['week_hours'] or m['flag_minutes_sigma']>2: raise ValueError('invalid manager assumptions')
    if set(f['allocation'])!=set(FIXTURE['allocation']): raise ValueError('allocation scope')
    allocated=sum(nat(v) for v in f['allocation'].values())
    e=econ.scenario(f['volume'],f['baseline_min'],f['handle_min'],f['review_min'],f['exception_min'],f['exceptions'],f['cash_hours'],f['rate'],f['run_cost'],f['transition_cost'],f['worker_share'])
    capacity=float(e['net_hours']); remaining=float(e['capacity_only_hours'])
    w=work.week(f['reports'],m); approval=work.approval_hours(f['reports'],m)
    blockers=[]
    if capacity<0: blockers.append('negative_capacity')
    if allocated>remaining: blockers.append('overallocated_capacity')
    if w['total']>m['week_hours']+1e-9 or approval>m['approval_budget_hours']+1e-9: blockers.append('manager_capacity')
    return {'scope':f['tenant'],'period':f['period'],'input_digest':digest(f),'baseline_hours':f['volume']*f['baseline_min']/60,'net_hours':capacity,'net_fte_equivalent':capacity/f['productive_hours_per_fte'],'allocated_hours':allocated,'unallocated_hours':remaining-allocated,'manager_total_hours':w['total'],'manager_approval_hours':approval,'economics':{k:str(v) for k,v in e.items()},'blockers':blockers,'individual_decisions':False}

class Pilot:
    """Local version-bound proposal and consultation ledger. No dispatcher or external write."""
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS proposals(id TEXT PRIMARY KEY, digest TEXT NOT NULL, state TEXT NOT NULL)')
        self.db.commit()
    def propose(self,pid,f):
        p=plan(f); d=digest(p)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.db.execute('SELECT digest,state FROM proposals WHERE id=?',(pid,)).fetchone()
            if old:
                if old[0]!=d: raise ValueError('proposal collision')
                return old[1],d
            s='BLOCKED' if p['blockers'] else 'PROPOSED'
            self.db.execute('INSERT INTO proposals VALUES(?,?,?)',(pid,d,s))
        return s,d
    def review(self,pid,d,records,fail=False):
        # Caller-supplied roles/records: deliberate local trust boundary, NOT authenticated consultation.
        if not isinstance(records,list) or len(records)!=3: raise ValueError('three distinct records required')
        required={'operations_owner','employee_representative','risk_reviewer'}
        if any(set(r)!={'role','actor','digest','outcome'} or r['digest']!=d or r['outcome']!='ready_for_review' or not r['actor'] for r in records): raise ValueError('invalid review')
        if {r['role'] for r in records}!=required or len({r['actor'] for r in records})!=3: raise ValueError('separation')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.db.execute('SELECT digest,state FROM proposals WHERE id=?',(pid,)).fetchone()
            if not old or old[0]!=d or old[1] not in ('PROPOSED','LOCAL_REVIEW_READY'): raise ValueError('stale or blocked')
            self.db.execute("UPDATE proposals SET state='LOCAL_REVIEW_READY' WHERE id=?",(pid,))
            if fail: raise RuntimeError('injected before commit')
        return {'state':'LOCAL_REVIEW_READY','production_authorised':False,'employment_action':False}
    def state(self,pid): return self.db.execute('SELECT state FROM proposals WHERE id=?',(pid,)).fetchone()[0]

def reviews(d): return [dict(role=r,actor='mock-'+r,digest=d,outcome='ready_for_review') for r in ('operations_owner','employee_representative','risk_reviewer')]
def run():
    import copy
    cases={}
    for name,change in [('base',{}),('exception_surge',{'exceptions':2400}),('growth',{'volume':15000}),('cash_conversion',{'cash_hours':600})]:
        f=copy.deepcopy(FIXTURE);f.update(change);cases[name]=plan(f)
    f=copy.deepcopy(FIXTURE);f['manager']['p_flag']=.6;cases['review_surge']=plan(f)
    db=Pilot(':memory:');s,d=db.propose('demo',FIXTURE)
    try: db.review('demo',d,reviews(d),fail=True)
    except RuntimeError: pass
    after_failure=db.state('demo');ready=db.review('demo',d,reviews(d))
    return {'cases':cases,'initial_state':s,'after_failed_commit':after_failure,'synthetic_review':ready,'negative_consultation_truth':{'actual_consultation':False,'caller_claimed_records':True,'gate':ready,'acceptance':'FAIL: no independent verification of consultation or reviewer identity'}}
if __name__=='__main__': print(json.dumps(run(),indent=2))
