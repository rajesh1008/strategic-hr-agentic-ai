import pytest
from dataclasses import replace
from lab import *

def test_demo():
 d=demo();assert d['standard_A']==.6 and d['standard_B']==.7;assert d['raw_A']>d['raw_B'];assert d['early_rate']==.1;assert d['revised_rate']==120/1020;assert d['capacity_gap']=={'30':32,'60':14,'90':0}
@pytest.mark.parametrize('cells',[{'A':(20,1)},{'A':(20,19)},{'A':(12,6)},{'A':(0,0)},{'A':(100,50),'B':(21,9)}])
def test_suppression(cells):assert release(cells)=={'status':'withheld'}
@pytest.mark.parametrize('cells',[{}, {'A':(10,11)},{'A':(-1,0)},{'A':(True,0)},{'A':(10,1.2)},{'':(100,50)}])
def test_bad_counts(cells):
 with pytest.raises(ValueError):release(cells)
def test_threshold():assert release({'A':(20,10)})['status']=='aggregate_only'
def test_composition():assert standardise({'x':(10,2),'y':(10,8)},{'x':1,'y':3})==.65
@pytest.mark.parametrize('weights',[{}, {'x':0},{'x':-1},{'x':True},{'y':1}])
def test_invalid_weight(weights):
 with pytest.raises(ValueError):standardise({'x':(10,2)},weights)
R=Observation('DEMO','R1','openings','2026-09-30','2026-10-20',100,'positions','unadjusted')
def test_vintage_order():assert vintage([R,replace(R,published='2026-11-20',value=120)],'2026-10-31')==vintage([replace(R,published='2026-11-20',value=120),R,R],'2026-10-31')
def test_collision():
 with pytest.raises(ValueError):vintage([R,replace(R,value=101)],'2026-12-01')
@pytest.mark.parametrize('r',[replace(R,published='2026-09-01'),replace(R,value=-1),replace(R,unit='people'),replace(R,basis='adjusted'),replace(R,metric='posts')])
def test_bad_vintage(r):
 with pytest.raises(ValueError):vintage([r],'2026-12-01')
def test_missing_denom():
 with pytest.raises(ValueError):opening_rate([R],'2026-12-01','DEMO','R1','2026-09-30')
def test_differencing_negative():
 a=release({'A':(100,50)});b=release({'A':(101,51)});assert a['status']==b['status']=='aggregate_only';assert round(b['cells']['A']['n']*b['cells']['A']['rate'])-round(a['cells']['A']['n']*a['cells']['A']['rate'])==1
@pytest.mark.parametrize('x',[-1,101,True])
def test_bad_capacity(x):
 with pytest.raises(ValueError):capacity(120,70,60,x)
