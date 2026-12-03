"""Synthetic, read-only capacity and case-service laboratory. No statutory rules."""
from itertools import product
from datetime import datetime, timezone
from dataclasses import dataclass

def integer(x):
    return type(x) is int and x >= 0

def plan(demand, templates, caps, costs):
    """Exact bounded enumeration of aggregate shift counts, not employee assignments."""
    n=len(demand)
    if not n or not templates or len(templates)!=len(caps) or len(caps)!=len(costs): raise ValueError('shape')
    if not all(integer(x) for x in (*demand,*caps,*costs)) or not all(len(t)==n and all(type(v) is int and v in (0,1) for v in t) for t in templates): raise ValueError('input')
    if __import__('math').prod(c+1 for c in caps)>1000000: raise ValueError('enumeration limit')
    best=None
    for x in product(*(range(c+1) for c in caps)):
        coverage=tuple(sum(t[j]*k for t,k in zip(templates,x)) for j in range(n))
        if any(a<b for a,b in zip(coverage,demand)): continue
        objective=(sum(c*k for c,k in zip(costs,x)),sum(a-b for a,b in zip(coverage,demand)),x)
        if best is None or objective<best[0]: best=(objective,coverage)
    if best is None: return {'status':'infeasible','dispatch':False}
    return {'status':'proposal','counts':best[0][2],'cost':best[0][0],'coverage':best[1],'dispatch':False}

def instant(s):
    d=datetime.fromisoformat(s)
    if d.tzinfo is None or d.utcoffset() is None: raise ValueError('offset required')
    return d.astimezone(timezone.utc)

def attendance(intervals, planned_minutes):
    """Reconcile explicitly attested work intervals; never infer wage or absence."""
    if not integer(planned_minutes): raise ValueError('planned')
    by_id={}
    for key,start,end in intervals:
        a,b=instant(start),instant(end)
        if b<=a or (b-a).total_seconds()%60: raise ValueError('interval')
        if key in by_id and by_id[key]!=(a,b): raise ValueError('revision collision')
        by_id[key]=(a,b)
    ordered=sorted(by_id.values())
    if any(b>c for (_,b),(c,_) in zip(ordered,ordered[1:])): raise ValueError('overlap')
    minutes=sum(int((b-a).total_seconds()/60) for a,b in ordered)
    return {'attested_minutes':minutes,'variance':minutes-planned_minutes,'review':minutes!=planned_minutes or not ordered,'payroll_write':False}

@dataclass(frozen=True)
class Case:
    key:str
    opened:int
    human:int|None=None
    resolved:int|None=None
    reopened:bool=False
    confidential:bool=False

def service(cases, now, target=15):
    """Wall-clock human route SLI over matured intakes, not vendor closure volume."""
    if not integer(now) or not integer(target) or target==0: raise ValueError('clock')
    ids=set();good=bad=pending=closed=0
    for c in cases:
        if c.key in ids or not integer(c.opened) or c.opened>now: raise ValueError('intake')
        ids.add(c.key)
        for t in (c.human,c.resolved):
            if t is not None and (not integer(t) or not c.opened<=t<=now): raise ValueError('event time')
        if c.resolved is not None and not c.reopened: closed+=1
        if now-c.opened<target: pending+=1
        elif c.human is not None and c.human-c.opened<=target: good+=1
        else: bad+=1
    return {'intake':len(ids),'good':good,'bad':bad,'pending':pending,'closed':closed,'sli':good/(good+bad) if good+bad else None}

def route(category):
    # Caller classification is untrusted in production; no text classifier here.
    if category in ('grievance','safety','harassment','pay_dispute'): return {'queue':'restricted_human','dispatch':False}
    if category=='policy': return {'queue':'read_only','dispatch':False}
    return {'queue':'human_triage','dispatch':False}

def demo():
    templates=((1,1,0),(0,1,1),(1,0,0),(0,0,1)); caps=(5,5,5,5);costs=(80,80,45,45)
    cases=[Case('a',0,5,8),Case('b',0,None,2),Case('c',0,16,18),Case('d',0,10,11,True),Case('e',25)]
    return {'roster':plan((4,5,4),templates,caps,costs),'surge':plan((11,5,4),templates,caps,costs),'attendance':attendance([('x','2026-11-01T01:30:00-04:00','2026-11-01T01:30:00-05:00')],60),'service':service(cases,30),'route':route('grievance')}
if __name__=='__main__':
    import json
    print(json.dumps(demo(),indent=2))
