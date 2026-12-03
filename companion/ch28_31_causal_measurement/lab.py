"""Synthetic organisational intervention and measurement-error laboratory.
No employee-level decision or external service. Graphs are supplied, not learned.
"""
import json
import numpy as np
import networkx as nx


def separated(g, x, y, given=()):
    """D-separation via ancestral restriction and moralisation."""
    z=set(given)
    if not nx.is_directed_acyclic_graph(g) or x==y or {x,y}&z or not ({x,y}|z)<=set(g):
        raise ValueError('invalid DAG or query')
    ancestors={x,y}|z
    for node in tuple(ancestors):
        ancestors |= nx.ancestors(g,node)
    sub=g.subgraph(ancestors)
    moral=sub.to_undirected()
    for node in sub:
        parents=list(sub.predecessors(node))
        moral.add_edges_from((a,b) for i,a in enumerate(parents) for b in parents[i+1:])
    moral.remove_nodes_from(z)
    return not nx.has_path(moral,x,y)


def backdoor(g, a, y, given=()):
    z=set(given)
    if not nx.is_directed_acyclic_graph(g) or a==y or not ({a,y}|z)<=set(g) or {a,y}&z:
        raise ValueError('invalid DAG or query')
    if z & nx.descendants(g,a):
        return False
    cut=g.copy(); cut.remove_edges_from(list(cut.out_edges(a)))
    return separated(cut,a,y,z)


def slope(y,*columns):
    y=np.asarray(y,float); cols=[np.asarray(c,float) for c in columns]
    if y.ndim!=1 or len(y)<3 or not cols or any(c.shape!=y.shape for c in cols):
        raise ValueError('invalid shapes')
    x=np.column_stack([np.ones(len(y)),*cols])
    if not np.isfinite(x).all() or not np.isfinite(y).all() or np.linalg.matrix_rank(x)!=x.shape[1]:
        raise ValueError('non-finite or rank-deficient design')
    return float(np.linalg.lstsq(x,y,rcond=None)[0][1])


def standardised(a,y,c):
    a,y,c=map(np.asarray,(a,y,c))
    if not (a.ndim==y.ndim==c.ndim==1 and len(a)==len(y)==len(c)>0) or not np.isin(a,[0,1]).all() or not np.isfinite(y).all() or not np.isfinite(c).all():
        raise ValueError('invalid inputs')
    value=0.0; min_cell=len(a)
    for level in np.unique(c):
        m=c==level; t=y[m&(a==1)]; k=y[m&(a==0)]
        if not len(t) or not len(k): raise ValueError('positivity failure')
        min_cell=min(min_cell,len(t),len(k)); value+=m.mean()*(t.mean()-k.mean())
    return float(value),int(min_cell)


def reliability(w1,w2):
    w1,w2=map(lambda w:np.asarray(w,float),(w1,w2))
    if w1.shape!=w2.shape or w1.ndim!=1 or len(w1)<3 or not np.isfinite(w1).all() or not np.isfinite(w2).all():raise ValueError('invalid paired measurements')
    v1,v2=np.var(w1,ddof=1),np.var(w2,ddof=1)
    if min(v1,v2)<=0: raise ValueError('constant measurement')
    r=float(np.cov(w1,w2,ddof=1)[0,1]/((v1+v2)/2))
    if not 0<r<=1:raise ValueError('inadmissible reliability estimate')
    return r


def corrected_slope(b,r):
    if not np.isfinite(b) or not np.isfinite(r) or not 0<r<=1:raise ValueError('invalid slope or reliability')
    return float(b/r)


def prevalence(q,sensitivity,specificity):
    if not all(np.isfinite(x) and 0<=x<=1 for x in (q,sensitivity,specificity)):raise ValueError('invalid probability')
    j=sensitivity+specificity-1
    if j<=0:raise ValueError('non-informative or reversed classifier')
    p=(q+specificity-1)/j
    if not 0<=p<=1:raise ValueError('incompatible error assumptions')
    return float(p)


def experiment(seed=5501,n=20000):
    rng=np.random.default_rng(seed)
    # C is pre-programme team workload category. A is offer, M is practice time.
    c=rng.binomial(1,.5,n); a=rng.binomial(1,.2+.6*c,n)
    em=rng.normal(size=n); ey=rng.normal(size=n)
    m=.8*a+.6*c+em; y=.4*a+.5*m+1.2*c+ey
    # Structural intervention keeps the exogenous noise fixed.
    y1=.4+.5*(.8+.6*c+em)+1.2*c+ey
    y0=.5*(.6*c+em)+1.2*c+ey
    g=nx.DiGraph([('C','A'),('C','M'),('C','Y'),('A','M'),('A','Y'),('M','Y')])
    adj,mincell=standardised(a,y,c)
    # Separate randomised zero-effect case: post-outcome survey response S.
    ar=rng.binomial(1,.5,n); yr=rng.normal(size=n)
    s=(1.5*ar+yr+rng.normal(size=n)>.75)
    cg=nx.DiGraph([('A','S'),('Y','S')])
    # Classical error: independent paired validation and analysis samples.
    xv=rng.normal(size=n//2); wv1=xv+rng.normal(size=len(xv)); wv2=xv+rng.normal(size=len(xv))
    r=reliability(wv1,wv2)
    x=rng.normal(size=n); e=rng.normal(size=n); out=2*x+e
    w=x+rng.normal(size=n); wd=x+.7*out+rng.normal(size=n)
    b=slope(out,w); bd=slope(out,wd)
    # Misclassification example: independently generated labels, differential error excluded by construction.
    actual=rng.binomial(1,.3,n); observed=rng.random(n)<np.where(actual==1,.85,.1)
    q=float(observed.mean())
    return {'seed':seed,'n_per_main_experiment':n,'validation_n':len(xv),
      'causal':{'true_total':float(np.mean(y1-y0)),'true_direct':.4,'true_indirect':.4,'naive':slope(y,a),'adjusted':adj,'min_cell':mincell,'adjusted_with_mediator':slope(y,a,c,m),'propensity_by_c':[float(a[c==i].mean()) for i in (0,1)],'backdoor_empty':backdoor(g,'A','Y'),'backdoor_c':backdoor(g,'A','Y',['C']),'backdoor_c_m':backdoor(g,'A','Y',['C','M'])},
      'collider':{'true_total':0,'full':slope(yr,ar),'selected':slope(yr[s],ar[s]),'adjusted_on_s':slope(yr,ar,s),'selected_n':int(s.sum()),'separated_unconditional':separated(cg,'A','Y'),'separated_given_s':separated(cg,'A','Y',['S'])},
      'measurement':{'true_slope':2,'latent_oracle_slope':slope(out,x),'naive':b,'validation_reliability':r,'corrected':corrected_slope(b,r),'sensitivity':{str(k):corrected_slope(b,k) for k in (.35,.5,.65)},'differential_naive':bd,'invalid_classical_correction':corrected_slope(bd,r),'true_prevalence':float(actual.mean()),'observed_prevalence':q,'corrected_prevalence':prevalence(q,.85,.9)}}

if __name__=='__main__':print(json.dumps(experiment(),indent=2))
