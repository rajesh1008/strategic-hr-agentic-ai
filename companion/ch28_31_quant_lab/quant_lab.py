"""Synthetic group-level programme evaluation; no employee-level decisions."""
import numpy as np
from scipy.special import betaln, logsumexp
from scipy.stats import beta, betabinom, binom

GROUPS=('A','B','C','D')
BASE=np.array([.40,.65,.72,.45]); EFFECT=np.array([.20,.08,-.08,.03])
def trial(seed, n=500):
    if n<2: raise ValueError('at least two per arm')
    rng=np.random.default_rng(seed)
    # Balanced random assignment within each programme cohort; row order shuffled.
    g=np.repeat(np.arange(4),2*n); t=np.tile(np.repeat([0,1],n),4)
    y=rng.binomial(1,BASE[g]+EFFECT[g]*t); p=rng.permutation(len(g))
    return g[p],t[p],y[p]
def effects(data):
    g,t,y=map(np.asarray,data)
    if not (len(g)==len(t)==len(y)) or not np.isin(g,range(4)).all() or not np.isin(t,[0,1]).all() or not np.isin(y,[0,1]).all(): raise ValueError('bad data')
    out=[]
    for k in range(4):
        a,b=y[(g==k)&(t==1)],y[(g==k)&(t==0)]
        if min(len(a),len(b))<2: raise ValueError('no overlap')
        d=float(a.mean()-b.mean()); se=float(np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)))
        out.append((d,se))
    return np.array(out)
def policy_value(data, selected, cost=.05):
    # Pre-specified balanced randomisation and equal target cohort weights.
    g,t,y=map(np.asarray,data); d=effects(data)
    if not set(selected)<=set(range(4)) or len(set(selected))!=len(selected): raise ValueError('invalid cohort set')
    # Stratified mean contrast against no programme; each cohort equally weighted.
    return float(sum(d[i,0]-cost for i in selected)/4),float(np.sqrt(sum(d[i,1]**2 for i in selected))/4)
def posterior(s,n,kgrid=(2,8,32,128)):
    s=np.asarray(s);n=np.asarray(n)
    if s.ndim!=1 or s.shape!=n.shape or not len(n) or not np.isfinite(s).all() or not np.isfinite(n).all() or np.any(s!=np.floor(s)) or np.any(n!=np.floor(n)) or np.any(s<0) or np.any(n<=0) or np.any(s>n): raise ValueError('invalid counts')
    kgrid=np.asarray(kgrid,dtype=float)
    if kgrid.ndim!=1 or not len(kgrid) or not np.isfinite(kgrid).all() or np.any(kgrid<=0) or len(set(kgrid))!=len(kgrid): raise ValueError('invalid prior grid')
    # Explicit finite hyperprior: equal mass on mu and concentration cells.
    mu,k=np.meshgrid(np.linspace(.05,.95,91),kgrid,indexing='ij');a=(mu*k).ravel();b=((1-mu)*k).ravel()
    logw=np.sum(betaln(a[:,None]+s,b[:,None]+n-s)-betaln(a[:,None],b[:,None]),axis=1)
    w=np.exp(logw-logsumexp(logw)); A=a[:,None]+s; B=b[:,None]+n-s
    return w,A,B

def mixture_cdf(x,w,A,B): return np.sum(w[:,None]*beta.cdf(x,A,B),axis=0)
def summary(s,n,hold_s,hold_n,kgrid=(2,8,32,128)):
    w,A,B=posterior(s,n,kgrid); mean=w@(A/(A+B)); lo=np.zeros(len(s));hi=np.ones(len(s))
    def q(p):
        l=lo.copy();h=hi.copy()
        for _ in range(45):
            m=(l+h)/2; side=mixture_cdf(m,w,A,B)<p;l=np.where(side,m,l);h=np.where(side,h,m)
        return (l+h)/2
    # Exact finite-mixture held-out count probabilities; compare simple baselines.
    hs=np.asarray(hold_s);hn=np.asarray(hold_n)
    if hs.shape!=A.shape[1:] or hn.shape!=hs.shape or np.any(hs<0) or np.any(hs>hn) or np.any(hn<=0) or np.any(hs!=np.floor(hs)) or np.any(hn!=np.floor(hn)): raise ValueError('invalid holdout')
    lp=np.logaddexp.reduce(np.log(w)[:,None]+betabinom.logpmf(hs,hn,A,B),axis=0)
    np_lp=betabinom.logpmf(hs,hn,np.asarray(s)+1,np.asarray(n)-s+1)
    cp_lp=binom.logpmf(hs,hn,np.sum(s)/np.sum(n))
    return {'mean':mean.tolist(),'lo':q(.025).tolist(),'hi':q(.975).tolist(),'heldout_log_score':float(lp.sum()),'no_pool_log_score':float(np_lp.sum()),'complete_pool_plugin_log_score':float(cp_lp.sum()),'heldout_expected':(hn*mean).tolist()}

def run():
    d=effects(trial(82));selected=np.flatnonzero(d[:,0]>.05).tolist();held=effects(trial(83)); v,se=policy_value(trial(83),selected)
    s=[3,19,62,150];n=[5,30,100,200];hs=[12,12,13,15];hn=[20]*4
    return {'uplift':{'train':d.tolist(),'heldout':held.tolist(),'selected':selected,'net_vs_none':v,'se':se,'true_net':float(sum(EFFECT[i]-.05 for i in selected)/4),'true_effects':EFFECT.tolist(),'n_per_arm_per_cohort':500},'bayes':summary(s,n,hs,hn),'bayes_weak_pool':summary(s,n,hs,hn,(2,4,8)),'counts':{'s':s,'n':n,'hold_s':hs,'hold_n':hn}}
if __name__=='__main__':
    import json;print(json.dumps(run(),indent=2))
