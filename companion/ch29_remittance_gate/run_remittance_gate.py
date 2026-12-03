from remittance_gate import *
from tempfile import TemporaryDirectory
from pathlib import Path
from copy import deepcopy
rows=[dict(employee='synthetic-a',period='2026-11',scheme='PF-DEMO',rule_version='demo-v1',paise=300000),dict(employee='synthetic-b',period='2026-11',scheme='PF-DEMO',rule_version='demo-v1',paise=216000)]
p=proposal('synthetic-batch','2026-11','PF-DEMO',rows,rows,200); out={}
for fault in ('clean','before_commit','after_commit','revoked','bad_readback'):
    with TemporaryDirectory() as d:
        a,b=Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate();s=ReceiptStore(Path(d)/'r.db',a.public_key(),b.public_key());sig={'reviewer':sign(a,p,'reviewer'),'finance':sign(b,p,'finance')}
        if fault=='revoked':s.revoked.add('reviewer')
        try:rec=s.submit(p,sig,100,identity='synthetic-dispatcher',fault=fault)
        except RuntimeError:rec=s.submit(p,sig,100,identity='synthetic-dispatcher')
        except Review:rec=None
        detected=None
        if fault=='bad_readback':
            bad=deepcopy(rec);bad['total_paise']+=1;detected=not confirmed(p,bad);rec=s.lookup(p['batch_id'])
        out[fault]={'confirmed':confirmed(p,rec),'receipt_count':s.db.execute('SELECT count(*) FROM receipts').fetchone()[0],'bad_readback_detected':detected}
print(json.dumps({'label':'synthetic local receipts only','wage_review':wage_review(1,'skilled',date(2026,11,30),date(2026,12,2),annexure=1,normal_full_month_attested=True,comparable_pay=D('27000')),'total_paise':p['total_paise'],'scenarios':out},indent=2))
