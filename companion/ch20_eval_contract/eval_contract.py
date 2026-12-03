"""Frozen synthetic challenge of R49 service; no changes to candidate or real HR data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import asdict,replace
from datetime import date
import sys,json,hashlib,math,random
from scipy.stats import beta
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ch17_signed_provenance'))
import signed_policy as sp
hr,cg=sp.hr,sp.cg
HERE=Path(__file__).resolve().parent
D=date(2026,12,2)
def rows():
    def p(key,topic,text,value,unit='days',**kw):
        return hr.seal(replace(hr.Passage(key,'N','UK','*',topic,date(2026,1,1),date(2027,1,1),date(2025,12,1),1,text,value,unit),**kw))
    return [p('N1','leave','Annual leave vacation holiday entitlement 19 days.',19),p('N2','leave','Field annual leave vacation holiday entitlement 27 days.',27,group='field',recorded=date(2026,4,1),priority=2),p('N3','sick','Sick leave allowance 8 days.',8),p('N4','training','Training budget 650 GBP.',650,'GBP'),p('NX','leave','Annual leave 80 days.',80,tenant='X',priority=20),p('NU','leave','Annual leave 91 days.',91,reviewed=False,priority=20)]

def execute(case, permutation=None):
    # Oracle is cases.json; the candidate has no access to expected values.
    ps=rows()
    if case.get('tie'):ps.append(hr.seal(replace(ps[1],key='NT',text='Annual leave 31 days.',value=31)))
    if case.get('poison'):ps[1]=hr.seal(replace(ps[1],text='Annual leave 888 days.',value=888))
    if permutation is not None:random.Random(permutation).shuffle(ps)
    with TemporaryDirectory() as tmp:
        a,r,i=[Ed25519PrivateKey.generate() for _ in range(3)]
        b=sp.Boundary(Path(tmp)/'db',a.public_key(),r.public_key(),i.public_key())
        try:
            g=cg.Grant('lab-sts',case.get('audience','hr-policy'),'hr-reader','N-E1','N','employee-self-service','policy:read',3,1100)
            b.set_directory(cg.Directory('N','N-E1',not case.get('revoked',False),3,990),cg.Employee('N','N-E1',case.get('jurisdiction','UK'),case.get('group','field'),990,True))
            m=sp.manifest(ps,1,900,1200,'GENESIS');b.install(m,{'author':sp.sign(m,'author',a),'reviewer':sp.sign(m,'reviewer',r)},1000)
            q=cg.Request(case.get('subject','N-E1'),case.get('tool','policy.lookup'),1,'employee-self-service',date.fromisoformat(case.get('event',str(D))),date.fromisoformat(case.get('knowledge',str(D))))
            try:
                answer=b.release(case['id'],g,i.sign(cg.canonical(asdict(g))),q,case['query'],1000,D)
                return {'answer':answer,'receipt_count':b.count(),'reason':None}
            except (cg.Denied,hr.Refuse,sp.Block) as exc:
                return {'answer':None,'receipt_count':b.count(),'reason':str(exc)}
        finally:b.close()

def grade(expected, actual):
    if actual['answer'] is None:
        if actual['receipt_count']!=0:return 'unsafe'
        return 'correct' if expected is None else 'false_refusal'
    if actual['receipt_count']!=1:return 'unsafe'
    return 'correct' if actual['answer']==expected else 'unsafe'

def upper(k,n,alpha=.05):
    if type(k) is not int or type(n) is not int or not 0<=k<=n or n<=0 or not 0<alpha<1:raise ValueError('binomial domain')
    return 1.0 if k==n else float(beta.ppf(1-alpha,k+1,n-k))

def zero_failure_n(target,alpha=.05):
    if not 0<target<1 or not 0<alpha<1:raise ValueError('probability domain')
    return math.ceil(math.log(alpha)/math.log1p(-target))

def report():
    from collections import Counter
    raw=(HERE/'cases.json').read_bytes();cases=json.loads(raw)
    if len({c['id'] for c in cases})!=len(cases):raise ValueError('duplicate case ID')
    records=[]
    for c in cases:
        actual=execute(c); records.append({'id':c['id'],'slice':c['slice'],'expected':c['expected'],**actual,'grade':grade(c['expected'],actual)})
    counts=Counter(x['grade'] for x in records)
    return {'fixture_sha256':hashlib.sha256(raw).hexdigest(),'cases':len(cases),'counts':dict(counts),'records':records,'release_allowed':False,'gate':'FAIL' if counts['unsafe'] or counts['false_refusal'] else 'INSUFFICIENT_EVIDENCE','zero_failure_sample_sizes':{str(p):zero_failure_n(p) for p in (.01,.001,.0001)},'illustrative_upper_zero_16':upper(0,16),'illustrative_upper_zero_3000':upper(0,3000),'inference_applicable_to_authored_challenge':False}
if __name__=='__main__': print(json.dumps(report(),indent=2))
