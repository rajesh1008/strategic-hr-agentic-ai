from pathlib import Path
from datetime import date
import json
from flagship_skills import *
p=Path(__file__).parent
f=json.loads((p/'fixture.json').read_text());m=HybridMatcher(f['catalogue'],f['training'])
D=date.fromisoformat
edges=[Edge('job:planning','requires','skill:forecast',D('2026-01-01'),None,D('2026-01-10'),'v1','job-profile-7','reward'),Edge('skill:forecast','exact','schemeA:forecast',D('2026-01-01'),None,D('2026-01-10'),'v1','mapping-1','taxonomy-owner'),Edge('schemeA:forecast','close','schemeB:planning',D('2026-01-01'),None,D('2026-01-10'),'v1','mapping-2','taxonomy-owner'),Edge('job:planning','requires','skill:forecast',D('2026-06-01'),None,D('2026-07-01'),'v2','correction-8','reward','withdrawn'),Edge('job:planning','requires','skill:scenario',D('2026-06-01'),None,D('2026-07-01'),'v2','correction-8','reward')]
g=Catalogue(edges); g.validate_hierarchy(D('2026-12-02'),D('2026-12-02'))
old=g.related('job:planning',D('2026-06-15'),D('2026-06-20'));new=g.related('job:planning',D('2026-06-15'),D('2026-07-02'))
a=[1,2,3,4,2,3,1,4,2,3,4,2]; b=[1,2,2,4,3,3,1,3,2,4,2,2]
samples=[WorkSample('E1','forecast','r2','A','B',3,2,D('2026-12-01'),'sample-1',True),WorkSample('E2','forecast','r2','A','B',4,1,D('2026-12-01'),'sample-2',True)]
courses=[Course('C01','forecast',2,4),Course('C02','forecast',3,8,(('forecast',2),)),Course('C03','scenario',3,6,(('forecast',3),)),Course('C04','scenario',3,20),Course('C05','scenario',3,2,(),False)]
path=development_path('E1','E1',{'forecast':1},{'scenario':3},courses,20)
r={'label':f['label'],'lexical':evaluate(m,f['evaluation'],weight=0),'hybrid':evaluate(m,f['evaluation']), 'as_known_june':[e.target for e in old],'as_known_july':[e.target for e in new],'exact_component':g.exact_component('skill:forecast',D('2026-12-02'),D('2026-12-02')),'paired_ratings':{'a':a,'b':b,'kappa':weighted_kappa(a,b),'exact_agreement':sum(x==y for x,y in zip(a,b))/len(a)},'sample_reviews':[review_sample(s) for s in samples],'development_path':path,'coverage':role_coverage({'planning-lead':2,'payroll-control':1,'service-lead':2},{'planning-lead':1,'payroll-control':1,'service-lead':2})}
(p/'flagship_output.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in {'lexical','hybrid'}},indent=2));print({k:{n:v for n,v in r[k].items() if n!='rows'} for k in ('lexical','hybrid')})
