import numpy as np
import pytest
from quant_lab import *
def test_reproducible():
    assert all(np.array_equal(a,b) for a,b in zip(trial(82),trial(82)))
@pytest.mark.parametrize('seed',range(8))
def test_balance(seed):
    g,t,y=trial(seed,20);assert all(np.sum((g==i)&(t==j))==20 for i in range(4) for j in range(2))
def test_permutation():
    d=trial(82);assert np.allclose(effects(d),effects(tuple(a[::-1] for a in d)))
def test_no_overlap():
    g,t,y=trial(82);keep=(g!=0)|(t==0)
    with pytest.raises(ValueError):effects((g[keep],t[keep],y[keep]))
def test_invalid_y():
    g,t,y=trial(82);y[0]=3
    with pytest.raises(ValueError):effects((g,t,y))
def test_empty_policy():assert policy_value(trial(83),[])==(0.,0.)
def test_policy_identity():
    d=trial(83);assert np.isclose(policy_value(d,[0,1])[0],(effects(d)[:2,0].sum()-.1)/4)
@pytest.mark.parametrize('s,n',[([-1],[5]),([6],[5]),([1],[0]),([.5],[2]),([1,2],[2]),([float('nan')],[2])])
def test_invalid_counts(s,n):
    with pytest.raises(ValueError):posterior(s,n)
def test_weights():
    w,a,b=posterior([3,19,62,150],[5,30,100,200]);assert np.isclose(w.sum(),1) and np.all(a>0) and np.all(b>0)
def test_symmetry():
    w,a,b=posterior([5],[10]);assert np.isclose(w@(a/(a+b)),.5).all()
def test_quantiles():
    r=run()['bayes'];assert all(0<l<m<h<1 for l,m,h in zip(r['lo'],r['mean'],r['hi']))
def test_heldout_no_leak():
    a=summary([3,19],[5,30],[12,12],[20,20]);b=summary([3,19],[5,30],[1,1],[20,20]);assert a['mean']==b['mean'] and a['heldout_log_score']!=b['heldout_log_score']
def test_prior_sensitivity():
    r=run();assert r['bayes']['mean']!=r['bayes_weak_pool']['mean']
