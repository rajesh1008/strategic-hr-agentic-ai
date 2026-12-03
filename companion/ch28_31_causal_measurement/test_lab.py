import numpy as np
import networkx as nx
import pytest
from lab import separated,backdoor,slope,standardised,reliability,corrected_slope,prevalence,experiment

@pytest.fixture(scope='module')
def result():return experiment()

@pytest.mark.parametrize('edges,z,expected', [([('C','A'),('C','Y')],[],False),([('C','A'),('C','Y')],['C'],True),([('A','M'),('M','Y')],[],False),([('A','M'),('M','Y')],['M'],True),([('A','S'),('Y','S')],[],True),([('A','S'),('Y','S')],['S'],False),([('A','S'),('Y','S'),('S','D')],['D'],False)])
def test_dsep(edges,z,expected):assert separated(nx.DiGraph(edges),'A','Y',z)==expected

def test_invalid_graph():
    with pytest.raises(ValueError):separated(nx.DiGraph([('A','Y'),('Y','A')]),'A','Y')

def test_unknown_node():
    with pytest.raises(ValueError):backdoor(nx.DiGraph([('A','Y')]),'A','Z')

def test_backdoor(result):
    c=result['causal']; assert not c['backdoor_empty'] and c['backdoor_c'] and not c['backdoor_c_m']

def test_true_effect(result):assert result['causal']['true_total']==pytest.approx(.8)

def test_adjusted(result):assert abs(result['causal']['adjusted']-.8)<.08

def test_naive_bias(result):assert abs(result['causal']['naive']-.8)>.5

def test_mediator(result):assert abs(result['causal']['adjusted_with_mediator']-.4)<.06

def test_positivity(result):assert result['causal']['min_cell']>1000

def test_collider(result):
    c=result['collider'];assert abs(c['full'])<.05 and c['selected']<-.2 and c['adjusted_on_s']<-.2

def test_replicable(result):assert experiment()==result

def test_missing_overlap():
    with pytest.raises(ValueError):standardised([0,0,1,1],[1,2,3,4],[0,0,1,1])

def test_permutation():assert standardised([0,1,0,1],[1,2,3,5],[0,0,1,1])==standardised([1,0,1,0],[5,3,2,1],[1,1,0,0])

@pytest.mark.parametrize('x', [[1,1,1],[1,np.nan,3]])
def test_bad_slope(x):
    with pytest.raises(ValueError):slope([1,2,3],x)

def test_classical(result):
    m=result['measurement'];assert abs(m['naive']-1)<.08 and abs(m['corrected']-2)<.12

def test_wrong_error_model(result):assert abs(result['measurement']['invalid_classical_correction']-2)>.2

def test_prevalence(result):assert abs(result['measurement']['corrected_prevalence']-result['measurement']['true_prevalence'])<.02

@pytest.mark.parametrize('r',[0,-.1,1.1,float('nan')])
def test_reliability_gate(r):
    with pytest.raises(ValueError):corrected_slope(1,r)

def test_constant_pairs():
    with pytest.raises(ValueError):reliability([1,1,1],[1,2,3])

@pytest.mark.parametrize('args',[(.3,.4,.5),(.99,.8,.8),(-.1,.8,.8)])
def test_bad_prevalence(args):
    with pytest.raises(ValueError):prevalence(*args)
