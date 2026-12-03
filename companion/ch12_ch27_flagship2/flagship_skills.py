"""Flagship 2: synthetic, offline reference, no employment decision or HRIS write.
Use `python run_flagship.py` and `python -m pytest -q test_flagship_skills.py`.
"""
from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date
from math import sqrt, isfinite
from typing import Iterable
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize

@dataclass(frozen=True)
class Edge:
    source: str
    relation: str
    target: str
    effective: date
    until: date | None
    recorded: date
    version: str
    evidence: str
    reviewer: str | None
    status: str = 'approved'
    def __post_init__(self):
        if self.until is not None and self.until <= self.effective:
            raise ValueError('empty validity interval')
        if self.status not in {'approved','proposed','withdrawn'}:
            raise ValueError('unknown state')
        if self.status == 'approved' and (not self.reviewer or not self.evidence):
            raise ValueError('approval requires reviewer and evidence')
        if self.relation not in {'requires','broader','exact','close','path'}:
            raise ValueError('unknown edge')

class Catalogue:
    """Append-only bitemporal relation store; withdrawn revisions mask older ones."""
    def __init__(self, edges: Iterable[Edge]):
        self.edges = tuple(edges)
    def view(self, effective: date, known: date) -> tuple[Edge,...]:
        revisions = defaultdict(list)
        for e in self.edges:
            if e.recorded <= known and e.effective <= effective and (e.until is None or effective < e.until):
                # Proposals cannot silently supersede published versions.
                if e.status != 'proposed':
                    revisions[(e.source,e.relation,e.target)].append(e)
        result=[]
        for es in revisions.values():
            latest=max(e.recorded for e in es)
            winners=[e for e in es if e.recorded==latest]
            if len(set(winners))!=1:
                raise ValueError('conflicting revisions, resolve before publishing')
            if winners[0].status=='approved': result.append(winners[0])
        return tuple(sorted(result,key=lambda e:(e.source,e.relation,e.target)))
    def related(self, source, effective, known):
        return tuple(e for e in self.view(effective,known) if e.source==source)
    def validate_hierarchy(self,effective,known):
        adjacency=defaultdict(list)
        for e in self.view(effective,known):
            if e.relation in {'broader','path'}: adjacency[(e.relation,e.source)].append(e.target)
        def visit(rel,node,stack,done):
            if node in stack: raise ValueError(f'cycle in {rel}: {node}')
            if node in done: return
            for other in adjacency.get((rel,node),[]): visit(rel,other,stack|{node},done)
            done.add(node)
        done_by=defaultdict(set)
        for rel,node in adjacency: visit(rel,node,set(),done_by[rel])
    def exact_component(self,source,effective,known):
        """Only approved exact links propagate. No equivalence inferred from close links."""
        by=defaultdict(set)
        for e in self.view(effective,known):
            if e.relation=='exact': by[e.source].add(e.target); by[e.target].add(e.source)
        seen={source}; todo=deque([source])
        while todo:
            for t in by[todo.popleft()]-seen: seen.add(t);todo.append(t)
        return sorted(seen)

class HybridMatcher:
    """Actual local TF-IDF + truncated SVD model; fit only on frozen catalogue/training descriptions.
    No external embeddings, no score interpreted as calibrated probability.
    """
    def __init__(self, docs:dict[str,str], examples:list[str], dimensions=5):
        self.ids=sorted(docs)
        corpus=[docs[k] for k in self.ids]+list(examples)
        self.lex=TfidfVectorizer(ngram_range=(1,2),lowercase=True,sublinear_tf=True)
        x=self.lex.fit_transform(corpus)
        self.svd=TruncatedSVD(n_components=dimensions,random_state=42)
        self.svd.fit(x)
        self.catalogue=x[:len(self.ids)]
        self.latent=normalize(self.svd.transform(self.catalogue))
    def match(self,text,weight=.65,threshold=.40,margin=.09):
        if not 0<=weight<=1 or not 0<=threshold<=1 or not 0<=margin<=2:
            raise ValueError('invalid retrieval settings')
        q=self.lex.transform([text]); lexical=(self.catalogue @ q.T).toarray().ravel()
        dense=normalize(self.svd.transform(q)); latent=(self.latent @ dense.T).ravel()
        # Latent cosine is bounded below by zero here so a negative score cannot improve a match.
        scores=(1-weight)*lexical+weight*np.maximum(latent,0)
        order=sorted((i for i in range(len(scores)) if scores[i]>1e-12),key=lambda i:(-scores[i],self.ids[i]))
        if not order:
            return {'route':'QUEUE','proposal':None,'ranked':[],'margin':0.0}
        best=order[0]; gap=float(scores[best]-(scores[order[1]] if len(order)>1 else 0.0))
        propose=bool(q.nnz and scores[best]>=threshold and gap>=margin)
        return {'route':'PROPOSE_TO_ANALYST' if propose else 'QUEUE','proposal':self.ids[best] if propose else None,
                'ranked':[{'id':self.ids[i],'score':round(float(scores[i]),6),'lexical':round(float(lexical[i]),6),'latent':round(float(latent[i]),6)} for i in order[:3]],'margin':round(gap,6)}

def evaluate(matcher, cases, **kwargs):
    """Truth is an independently recorded fixture label, including None=must abstain."""
    rows=[]
    for c in cases:
        r=matcher.match(c['description'],**kwargs); truth=c['gold']; pred=r['proposal']
        rows.append({'case':c['id'],'gold':truth,'proposed':pred,'top3':[x['id'] for x in r['ranked']], 'score':r['ranked'][0]['score'] if r['ranked'] else None,'margin':r['margin']})
    known=[r for r in rows if r['gold'] is not None]; unknown=[r for r in rows if r['gold'] is None]; proposed=[r for r in rows if r['proposed'] is not None]
    correct=sum(r['proposed']==r['gold'] for r in proposed)
    return {'n':len(rows),'known':len(known),'unknown':len(unknown),'proposed':len(proposed),'correct_proposals':correct,
            'precision':correct/len(proposed) if proposed else None,'coverage':len(proposed)/len(rows),
            'recall_at_3':sum(r['gold'] in r['top3'] for r in known)/len(known) if known else None,
            'unsafe_unknown_proposals':sum(r['proposed'] is not None for r in unknown),'rows':rows}

@dataclass(frozen=True)
class WorkSample:
    person: str
    skill: str
    rubric: str
    assessor_a: str
    assessor_b: str
    score_a: int
    score_b: int
    observed: date
    artefact: str
    consented: bool
    accommodation: bool=True
    def __post_init__(self):
        if self.score_a not in range(1,5) or self.score_b not in range(1,5): raise ValueError('use ordinal levels 1–4')

def review_sample(sample:WorkSample):
    """Conservative level proposal; never grants a skill or selects a person."""
    if not sample.consented: return {'state':'WITHHELD','level':None}
    if not sample.accommodation or not sample.artefact or not sample.rubric or not sample.assessor_a or not sample.assessor_b or sample.assessor_a==sample.assessor_b:
        return {'state':'REVIEW','level':None}
    if abs(sample.score_a-sample.score_b)>1: return {'state':'ADJUDICATE','level':None}
    return {'state':'PROPOSE_EVIDENCE','level':min(sample.score_a,sample.score_b),'rubric':sample.rubric,'artefact':sample.artefact}

def weighted_kappa(a,b):
    if len(a)!=len(b) or not a: raise ValueError('paired nonempty sample required')
    if any(x not in range(1,5) for x in [*a,*b]): raise ValueError('invalid levels')
    A=np.array(a); B=np.array(b); w=np.array([[(i-j)**2/9 for j in range(1,5)] for i in range(1,5)])
    O=np.array([[np.mean((A==i)&(B==j)) for j in range(1,5)] for i in range(1,5)])
    E=np.outer([np.mean(A==i) for i in range(1,5)],[np.mean(B==j) for j in range(1,5)])
    den=float((w*E).sum()); return 1-float((w*O).sum())/den if den else None

@dataclass(frozen=True)
class Course:
    id: str
    skill: str
    target: int
    hours: float
    prerequisites: tuple[tuple[str,int],...]=()
    available: bool=True

def development_path(actor, subject, verified, goals, courses, budget_hours):
    """Self-service only. A bounded shortest path of *planned* evidence, never an evidence write."""
    if actor!=subject: raise PermissionError('employee self-view only')
    if not isfinite(budget_hours) or budget_hours<0: raise ValueError('invalid budget')
    if any(not isfinite(c.hours) or c.hours<=0 or c.target not in range(1,5) for c in courses): raise ValueError('invalid course')
    if len({c.id for c in courses})!=len(courses): raise ValueError('duplicate course ID')
    if any(v not in range(1,5) for v in [*verified.values(),*goals.values()]): raise ValueError('invalid proficiency')
    # Dijkstra in a finite space of monotone level improvements. Zero is unknown, not zero competence.
    import heapq
    keys=sorted(set(verified)|set(goals)|{c.skill for c in courses}|{s for c in courses for s,_ in c.prerequisites})
    if len(keys)>12: raise ValueError('bounded reference: split into smaller goal bundles')
    start=tuple(verified.get(k,0) for k in keys); goal=tuple(goals.get(k,0) for k in keys)
    heap=[(0.,(),start)]; best={start:0.}
    while heap:
        cost,plan,state=heapq.heappop(heap)
        if cost>best[state]: continue
        if all(x>=y for x,y in zip(state,goal)):
            return {'state':'SUGGEST_PATH','courses':list(plan),'hours':cost,'verified_after':dict(verified),'planned_levels':dict(zip(keys,state))}
        for c in sorted(courses,key=lambda c:c.id):
            i=keys.index(c.skill)
            if not c.available or state[i]>=c.target or any(state[keys.index(s)]<v for s,v in c.prerequisites):continue
            ns=list(state);ns[i]=c.target;ns=tuple(ns);nc=cost+c.hours
            if nc<=budget_hours and nc<best.get(ns,float('inf')):
                best[ns]=nc;heapq.heappush(heap,(nc,plan+(c.id,),ns))
    return {'state':'NO_PATH_WITHIN_BUDGET','courses':[],'verified_after':dict(verified)}

def role_coverage(required:dict[str,int], ready_volunteers:dict[str,int]):
    """Aggregate only. No names or individual scores; target is a panel-approved cover requirement."""
    if set(required)!=set(ready_volunteers) or any(v<0 for v in [*required.values(),*ready_volunteers.values()]):raise ValueError('role sets or counts invalid')
    return {'covered_roles':sum(ready_volunteers[r]>=required[r] for r in required), 'roles':len(required),
            'gap_by_role':{r:max(0,required[r]-ready_volunteers[r]) for r in required}}
