from recipient import *
import pytest, subprocess
@pytest.fixture
def lab(tmp_path):
    x=fixture(tmp_path);yield x;x[1].close();x[0].close()

def invoke(lab,op,**kw):return lab[-1].dispatch(request(lab[4],op,**kw))
def test_normal(lab):
    assert invoke(lab,'stage')=={'id':'x','state':'staged'}
    assert invoke(lab,'accept')['answer']=='24 days [L2]'
    assert invoke(lab,'accept')=={'state':'REFUSED'}
@pytest.mark.parametrize('op',['read','legacy.read','__getattribute__','mutate','deliver','debug'])
def test_closed(lab,op):assert invoke(lab,op)=={'state':'REFUSED'}
@pytest.mark.parametrize('changes',[{'recipient':'E2'},{'tenant':'B'},{'expires':1000},{'expires':2000},{'expires':True},{'query':'annual leave and salary'},{'id':'../x'}])
def test_scope(lab,changes):
    msg=request(lab[4],'stage');msg['request'].update(changes);msg['signature']=lab[4].sign(canonical(msg['request'])).hex();assert lab[-1].dispatch(msg)=={'state':'REFUSED'}
def test_wrong_signer(lab):assert lab[-1].dispatch(request(Ed25519PrivateKey.generate(),'stage'))=={'state':'REFUSED'}
def test_tamper(lab):
    invoke(lab,'stage');lab[1].db.execute("UPDATE envelopes SET payload=replace(payload,'24 days','99 days')");assert invoke(lab,'accept')=={'state':'REFUSED'}
def test_epoch(lab):
    invoke(lab,'stage');lab[1].mutate(lambda:lab[0].update_group('standard'));assert invoke(lab,'accept')=={'state':'REFUSED'}
def test_revocation(lab):
    invoke(lab,'stage');lab[1].mutate(lambda:lab[0].boundary.revoke('reviewer'));assert invoke(lab,'accept')=={'state':'REFUSED'}
def test_expired_envelope(lab):
    invoke(lab,'stage');assert lab[-1].dispatch(request(lab[4],'accept'),1030)=={'state':'REFUSED'}
def test_mismatched_query(lab):
    invoke(lab,'stage');assert invoke(lab,'accept',q='sick leave')=={'state':'REFUSED'}
def test_failure_retry(lab):
    invoke(lab,'stage');m=request(lab[4],'accept');g=lab[-1]
    with pytest.raises(Block):g.accept(m['request'],bytes.fromhex(m['signature']),fail=True)
    assert invoke(lab,'accept')['answer']=='24 days [L2]'
def test_noncooperating_change(lab):
    invoke(lab,'stage');m=request(lab[4],'accept');g=lab[-1]
    with pytest.raises(Block):g.accept(m['request'],bytes.fromhex(m['signature']),hook=lambda:lab[0].update_group('standard'))
def test_one_compromise(tmp_path):
    l=fixture(tmp_path,True);s,f,k,k2,r,g=l
    try:
        f.evidence['facts']['leave']='999 days [L2]';f.sig=k.sign(canonical(f.evidence));assert invoke(l,'stage')=={'state':'REFUSED'}
        g.second_claim['facts']['leave']='999 days [L2]';g.second_sig=k2.sign(canonical(g.second_claim));assert invoke(l,'stage',rid='y')['state']=='staged';assert invoke(l,'accept',rid='y')['answer']=='999 days [L2]' # known failure
    finally:f.close();s.close()
def test_duplicate_keys(lab):
    s,f,k,k2,r,g=lab
    with pytest.raises(Block):RecipientGate(f,f.key,f.evidence,f.sig,r.public_key(),g.signer)
def test_process(tmp_path):
    key=Ed25519PrivateKey.generate();messages=[request(key,'read'),request(key,'stage'),request(key,'accept'),request(key,'accept')]
    p=subprocess.run([sys.executable,str(Path(__file__).with_name('recipient.py')),str(tmp_path),public_bytes(key.public_key()).hex()],input='\n'.join(map(json.dumps,messages))+'\n',text=True,capture_output=True,timeout=30,check=True)
    assert [json.loads(x) for x in p.stdout.splitlines()]==[{'state':'REFUSED'},{'id':'x','state':'staged'},{'id':'x','answer':'24 days [L2]'},{'state':'REFUSED'}]
