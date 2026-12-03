"""Aggregate-only synthetic planning. No individual data or decision endpoint."""
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
import json

def count(x):
    if type(x) is not int or x < 0: raise ValueError('invalid count')
    return x

def release(cells,k=10):
    """One fixed partition; withhold entire view if any cell or complement small.
    No overlapping queries or totals served by this function. Not differential privacy.
    """
    if type(k) is not int or k<2 or not cells: raise ValueError('invalid partition')
    for name,(n,y) in cells.items():
        if not isinstance(name,str) or not name: raise ValueError('invalid label')
        count(n);count(y)
        if y>n: raise ValueError('numerator exceeds denominator')
    if any(min(y,n-y)<k for n,y in cells.values()): return {'status':'withheld'}
    return {'status':'aggregate_only','cells':{g:{'n':n,'rate':float(Fraction(y,n))} for g,(n,y) in sorted(cells.items())}}

def standardise(cells,weights):
    """Restricted analyst operation, not public release. Fixed common composition."""
    if set(cells)!=set(weights) or not weights or any(type(w) is not int or w<=0 for w in weights.values()): raise ValueError('invalid weights')
    for n,y in cells.values():
        count(n);count(y)
        if not n or y>n: raise ValueError('invalid cell')
    return float(sum(Fraction(weights[g]*y,n) for g,(n,y) in cells.items())/sum(weights.values()))

@dataclass(frozen=True)
class Observation:
    source:str; region:str; metric:str; period:str; published:str; value:int; unit:str; basis:str

def vintage(rows,cutoff):
    end=date.fromisoformat(cutoff); selected={}; seen={}
    for r in rows:
        p=date.fromisoformat(r.period);pub=date.fromisoformat(r.published);count(r.value)
        if pub<p or not r.source or not r.region: raise ValueError('bad provenance')
        if r.metric not in {'openings','hires','employment'} or r.unit!='positions' or r.basis!='unadjusted': raise ValueError('incompatible series')
        key=(r.source,r.region,r.metric,r.period,r.unit,r.basis); vkey=key+(r.published,)
        if vkey in seen and seen[vkey]!=r.value: raise ValueError('vintage collision')
        seen[vkey]=r.value
        if pub<=end and (key not in selected or r.published>selected[key].published): selected[key]=r
    return selected

def opening_rate(rows,cutoff,source,region,period):
    v=vintage(rows,cutoff)
    a=v.get((source,region,'openings',period,'positions','unadjusted'));b=v.get((source,region,'employment',period,'positions','unadjusted'))
    if not a or not b or a.value+b.value==0: raise ValueError('missing denominator')
    return float(Fraction(a.value,a.value+b.value))

def capacity(demand,internal,external,fill_pct):
    for x in (demand,internal,external,fill_pct):count(x)
    if fill_pct>100: raise ValueError('invalid fill assumption')
    return max(0,demand-internal-external*fill_pct//100)

def demo():
    a={'routine':(80,64),'complex':(20,8)};b={'routine':(20,18),'complex':(80,40)}
    def obs(metric,publication,value):return Observation('DEMO','R1',metric,'2026-09-30',publication,value,'positions','unadjusted')
    rows=[obs('openings','2026-10-20',100),obs('openings','2026-11-20',120),obs('employment','2026-10-20',900),obs('hires','2026-10-20',70)]
    return {'raw_A':.72,'raw_B':.58,'standard_A':standardise(a,{'routine':1,'complex':1}),'standard_B':standardise(b,{'routine':1,'complex':1}),'small_cell_release':release({'large':(100,40),'small':(12,2)}),'safe_fixture_release':release({'A':(100,72),'B':(100,58)}),'early_rate':opening_rate(rows,'2026-10-31','DEMO','R1','2026-09-30'),'revised_rate':opening_rate(rows,'2026-11-30','DEMO','R1','2026-09-30'),'capacity_gap':{str(p):capacity(120,70,60,p) for p in (30,60,90)},'cross_release_negative':{'old_total':100,'new_total':101,'difference':1,'warning':'separate threshold checks do not prevent differencing'}}
if __name__=='__main__':print(json.dumps(demo(),indent=2))
