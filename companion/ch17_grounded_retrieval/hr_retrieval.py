"""Synthetic policy search: trusted admission metadata, no external model or writes."""
from dataclasses import dataclass, replace
from datetime import date
from collections import Counter, defaultdict
from hashlib import sha256
from math import log
import re
from sklearn.feature_extraction.text import TfidfVectorizer

class Refuse(ValueError): pass
@dataclass(frozen=True)
class Scope:
    tenant: str; jurisdiction: str; group: str; purpose: str
    event: date; knowledge: date
@dataclass(frozen=True)
class Passage:
    key: str; tenant: str; jurisdiction: str; group: str; topic: str
    effective: date; until: date; recorded: date; priority: int
    text: str; value: int; unit: str; reviewed: bool=True
    digest: str=''

def seal(p):
    # Trusted fixture registration, not a signature or proof of legal authority.
    return replace(p,digest=sha256(p.text.encode()).hexdigest())

def eligible(p,s):
    return (p.reviewed and p.tenant==s.tenant and p.jurisdiction==s.jurisdiction
            and p.group in ('*',s.group) and p.effective<=s.event<p.until
            and p.recorded<=s.knowledge and s.purpose=='employee-self-service')

def admit(rows,s,today):
    if s.purpose!='employee-self-service' or max(s.event,s.knowledge)>today: raise Refuse('scope')
    groups=defaultdict(list); keys=set()
    for p in rows:
        if not eligible(p,s): continue
        if p.key in keys: raise Refuse('duplicate passage key')
        keys.add(p.key)
        if sha256(p.text.encode()).hexdigest()!=p.digest: raise Refuse('digest mismatch')
        groups[p.topic].append(p)
    admitted=[]; conflicts=[]
    for topic,ps in groups.items():
        top=max(p.priority for p in ps); winners=[p for p in ps if p.priority==top]
        if len(winners)!=1: conflicts.append(topic); continue
        admitted.append(winners[0])
    return admitted,sorted(conflicts)

def tokens(s):return re.findall(r'\w+',s.casefold())
def bm25(rows,q):
    docs=[tokens(p.text) for p in rows]; n=len(docs)
    if not n:return []
    avg=sum(map(len,docs))/n or 1; terms=set(tokens(q)); out=[]
    for p,d in zip(rows,docs):
        counts=Counter(d); score=0.
        for t in terms:
            f=counts[t]; df=sum(t in x for x in docs)
            score+=log(1+(n-df+.5)/(df+.5))*f*2.2/(f+1.2*(.25+.75*len(d)/avg))
        if score>0:out.append((p.key,score))
    return sorted(out,key=lambda x:(-x[1],x[0]))

def char_rank(rows,q):
    if not rows:return []
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5)); x=v.fit_transform([p.text for p in rows]); scores=(x@v.transform([q]).T).toarray().ravel()
    return sorted([(p.key,float(a)) for p,a in zip(rows,scores) if a>0],key=lambda x:(-x[1],x[0]))

def fusion(*rankings,k=60):
    if k<=0: raise ValueError('k')
    scores=defaultdict(float)
    for ranking in rankings:
        seen=set()
        for rank,(key,_) in enumerate(ranking,1):
            if key in seen:raise ValueError('duplicate rank')
            seen.add(key); scores[key]+=1/(k+rank)
    return sorted(scores,key=lambda key:(-scores[key],key))

# Curated synthetic topic routing; no semantic model or general intent classifier.
TOPICS={'annual leave':'leave','holiday entitlement':'leave','vacation':'leave','sick leave':'sick','illness':'sick','parental leave':'parental','new parent':'parental','training budget':'training','course allowance':'training'}
def route(query):
    found={v for k,v in TOPICS.items() if k in query.casefold()}
    if len(found)!=1:raise Refuse('unknown or ambiguous topic')
    return found.pop()

def search(rows,s,query,today):
    allowed,conflicts=admit(rows,s,today); topic=route(query)
    if topic in conflicts:raise Refuse('conflicting applicable sources')
    a=bm25(allowed,query); b=char_rank(allowed,query); fused=fusion(a,b)
    lookup={p.key:p for p in allowed}
    # Domain reranker: explicit topic first, then RRF. A missing topic is not a licence to guess.
    ranked=sorted(fused,key=lambda k:lookup[k].topic!=topic)
    good=[lookup[k] for k in ranked if lookup[k].topic==topic]
    if len(good)!=1:raise Refuse('no grounded evidence')
    p=good[0]; return p,{'bm25':[x[0] for x in a],'char':[x[0] for x in b],'fusion':fused,'reranked':ranked}

def claim(p):
    # Closed schema, no free text or model-supplied executable fields.
    return {'citation':p.key,'digest':p.digest,'value':p.value,'unit':p.unit}

def verify_claim(candidate,p):
    if type(candidate) is not dict or set(candidate)!=set(claim(p)):raise Refuse('claim schema')
    if type(candidate['value']) is not int or candidate!=claim(p):raise Refuse('claim mismatch')
    if p.unit not in ('days','GBP') or p.value<0:raise Refuse('fact schema')
    # This is an exact fact/quotation check, not an entailment model. Registry fact must match passage.
    if not re.search(r'(?<!\w)'+str(p.value)+r' '+re.escape(p.unit)+r'(?!\w)',p.text):raise Refuse('unsubstantiated fact')
    return f'{p.value} {p.unit} [{p.key}]'

D=date(2026,12,2)
def fixture():
    s=Scope('A','UK','field','employee-self-service',D,D)
    def p(key,topic,text,value,unit='days',**kw):
        base=Passage(key,'A','UK','*',topic,date(2026,1,1),date(2027,1,1),date(2025,12,1),1,text,value,unit)
        return seal(replace(base,**kw))
    rows=[p('L1','leave','Annual leave holiday entitlement 20 days.',20),p('L2','leave','Field annual leave vacation entitlement 24 days.',24,group='field',recorded=date(2026,2,1),priority=2),p('S1','sick','Sick leave illness allowance 10 days.',10),p('P1','parental','Parental leave new parent 30 days.',30),p('T1','training','Training budget course allowance 500 GBP.',500,'GBP'),p('B1','leave','Annual leave 99 days.',99,tenant='B',priority=99),p('D1','leave','Annual leave 88 days.',88,jurisdiction='DE',priority=99),p('X1','leave','Annual leave 77 days.',77,reviewed=False,priority=99),p('F1','leave','Annual leave 66 days.',66,recorded=date(2027,1,1),priority=99)]
    return s,rows
