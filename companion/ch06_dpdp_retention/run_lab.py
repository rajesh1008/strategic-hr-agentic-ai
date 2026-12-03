from retention import *
from dataclasses import replace
D=date(2027,8,1); P={'vendor','backup'}
r=Record('synthetic','R1','closed-case',date(2026,5,1),date(2027,5,1),False,True,('primary','vendor','backup'))
a=('privacy_reviewer',digest(r));e=[receipt(r,x) for x in r.locations];o={x:False for x in r.locations}
# Actual local dictionary deletion and readback; deliberately retain hidden replica.
stores={x:{r.record:'synthetic payload'} for x in (*r.locations,'unknown_replica')}
for x in r.locations: del stores[x][r.record]
observed={x:r.record in stores[x] for x in r.locations}
result={'plan':plan(r,D,P),'held':plan(replace(r,hold=True),D,P),'unapproved':plan(replace(r,approved_schedule=False),D,P),'missing_receipt':verify(r,D,P,a,e[:-1],observed),'known_residue':verify(r,D,P,a,e,dict(observed,backup=True)),'local_complete':verify(r,D,P,a,e,observed),'hidden_replica_present':r.record in stores['unknown_replica'],'production_gate':'FAIL','data':'synthetic local dictionaries; no real deletion or authenticated receipt'}
print(json.dumps(result,indent=2))
