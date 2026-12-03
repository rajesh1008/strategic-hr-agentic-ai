from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from catalogue_publish import *

def main():
    results=[]
    for fault in (None,'before_commit','after_commit','bad_readback','revoked'):
        with TemporaryDirectory() as d:
            t=Target(Path(d)/'target.db'); k=Ed25519PrivateKey.generate(); p=Publisher(Path(d)/'outbox.db',t,{'steward-key':k.public_key()})
            x={'catalogue':'hartwell-skills','base':0,'version':1,'rows':[{'job':'job:planning','skill':'skill:scenario','level':3}],'origin':'steward-reviewed','evidence':'review-17'}
            a=envelope(x,'request-1','steward-key',100); p.enqueue('catalogue-steward',x,a,k.sign(canonical(a)),10)
            if fault=='revoked': p.revoke('security-admin','steward-key')
            first='confirmed'
            try:p.dispatch('catalogue-dispatcher','request-1',11,fault)
            except (Denied,Uncertain) as e:first=type(e).__name__+': '+str(e)
            intermediate={'outbox':p.state('request-1'),'version':t.readback()['version']}
            if fault!='revoked':p.dispatch('catalogue-dispatcher','request-1',12)
            results.append({'fault':fault or 'none','first_attempt':first,'intermediate':intermediate,'final_outbox':p.state('request-1'),'final_version':t.readback()['version'],'receipts':t.db.execute('SELECT count(*) FROM receipt').fetchone()[0]})
            p.db.close();t.db.close()
    print(json.dumps({'label':'synthetic local SQLite lab; no HRIS write','scenarios':results},indent=2))
if __name__=='__main__': main()
