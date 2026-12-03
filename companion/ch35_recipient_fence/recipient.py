"""R63 local recipient acceptance lab; all keys, identities and facts synthetic."""
from pathlib import Path
import sys, json, re, tempfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.exceptions import InvalidSignature
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ch35_delivery_fence'))
import fence as prior
from fence import Block, canonical, digest, single_intent

def public_bytes(k):return k.public_bytes(Encoding.Raw,PublicFormat.Raw)

def verify(key,claim,sig):
    try:key.verify(sig,canonical(claim))
    except (InvalidSignature,ValueError,TypeError) as e:raise Block('invalid signature') from e

class RecipientGate:
    def __init__(self,fence, second_key, second_claim, second_sig, recipient_key, signer):
        if public_bytes(second_key)==public_bytes(fence.key):raise Block('fact keys must differ')
        self.f=fence;self.second_key=second_key;self.second_claim=second_claim;self.second_sig=second_sig
        self.recipient_key=recipient_key;self.signer=signer
        self.f.db.execute('CREATE TABLE IF NOT EXISTS envelopes(id TEXT PRIMARY KEY, payload TEXT NOT NULL, signature BLOB NOT NULL, accepted INTEGER NOT NULL)')
    def quorum(self,q,answer,now):
        self.f.truth(q,answer,now)
        c=self.second_claim;verify(self.second_key,c,self.second_sig)
        if c!=self.f.evidence:raise Block('fact authorities disagree')
    def auth(self,request,sig,op,now):
        verify(self.recipient_key,request,sig)
        if set(request)!={'op','id','query','recipient','tenant','expires'} or request['op']!=op or request['recipient']!='E1' or request['tenant']!='A' or type(request['expires']) is not int or not now<request['expires']<=now+60:raise Block('recipient scope')
        if type(request['id']) is not str or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',request['id']):raise Block('request id')
        return single_intent(request['query'])
    def stage(self,request,sig,now=1000):
        q=self.auth(request,sig,'stage',now);rid=request['id']
        # Only a receipt is exposed; no envelope or answer leaves the worker.
        # R62's prepare is durable but stage/accept are deliberately separate.
        self.f.prepare(rid,q,now=now)
        with self.f.tx():
            epoch=self.f.epoch();fp=self.f.fingerprint()
            row=self.f.db.execute('SELECT intent,epoch,fingerprint,result_hash,consumed FROM pending WHERE id=?',(rid,)).fetchone()
            if not row or row[:3]!=(self.f._intent(q,'E1','policy.lookup'),epoch,fp) or row[4]:raise Block('stale pending')
            answer=self.f.service.read(rid+':stage63',q,now=now);self.quorum(q,answer,now)
            if fp!=self.f.fingerprint() or digest(answer)!=row[3]:raise Block('changed evidence')
            payload={'id':rid,'tenant':'A','recipient':'E1','query':q,'epoch':epoch,'fingerprint':fp,'answer':answer,'expires':min(request['expires'],now+30)}
            data=canonical(payload).decode();signed=self.signer.sign(canonical(payload))
            previous=self.f.db.execute('SELECT payload,signature,accepted FROM envelopes WHERE id=?',(rid,)).fetchone()
            if previous and (previous!=(data,signed,0)):raise Block('envelope collision')
            self.f.db.execute('INSERT OR IGNORE INTO envelopes VALUES(?,?,?,0)',(rid,data,signed))
        return {'id':rid,'state':'staged'}
    def accept(self,request,sig,now=1000,fail=False,hook=None):
        q=self.auth(request,sig,'accept',now);rid=request['id']
        with self.f.tx():
            epoch=self.f.epoch();fp=self.f.fingerprint()
            row=self.f.db.execute('SELECT payload,signature,accepted FROM envelopes WHERE id=?',(rid,)).fetchone()
            if not row or row[2]:raise Block('missing or accepted envelope')
            p=json.loads(row[0]);verify(self.signer.public_key(),p,row[1])
            if set(p)!={'id','tenant','recipient','query','epoch','fingerprint','answer','expires'} or (p['id'],p['tenant'],p['recipient'],p['query'],p['epoch'],p['fingerprint'])!=(rid,'A','E1',q,epoch,fp) or not now<p['expires']:raise Block('stale envelope')
            answer=self.f.service.read(rid+':accept63',q,now=now);self.quorum(q,answer,now)
            if hook:hook()
            if self.f.fingerprint()!=fp or answer!=p['answer']:raise Block('changed delivery evidence')
            self.f.db.execute('UPDATE envelopes SET accepted=1 WHERE id=?',(rid,));self.f.db.execute('UPDATE pending SET consumed=1 WHERE id=?',(rid,))
            if fail:raise Block('injected precommit failure')
        return {'id':rid,'answer':answer} # no claim of network atomicity
    def dispatch(self,message,now=1000):
        # No reflection, raw legacy read, mutation, hook or clock field.
        try:
            if type(message) is not dict or set(message)!={'request','signature'}:raise Block('closed protocol')
            r=message['request'];sig=bytes.fromhex(message['signature']);op=r.get('op')
            if op=='stage':return self.stage(r,sig,now)
            if op=='accept':return self.accept(r,sig,now)
            raise Block('closed operation')
        except (Block,prior.hris.Reject,prior.policy.Block,prior.cg.Denied,prior.hr.Refuse,ValueError,TypeError,AttributeError,KeyError):return {'state':'REFUSED'}

def fixture(root,poison=False):
    s,f,k=prior.fixture(root,poison);k2=Ed25519PrivateKey.generate();c2=prior.evidence();r=Ed25519PrivateKey.generate();sender=Ed25519PrivateKey.generate()
    return s,f,k,k2,r,RecipientGate(f,k2.public_key(),c2,k2.sign(canonical(c2)),r.public_key(),sender)

def request(key,op,rid='x',q='annual leave',**changes):
    r={'op':op,'id':rid,'query':q,'recipient':'E1','tenant':'A','expires':1040};r.update(changes)
    return {'request':r,'signature':key.sign(canonical(r)).hex()}

if __name__=='__main__':
    # Separate worker process owns fixture and key material. Public pipe accepts only the closed protocol.
    # Test harness receives a recipient signing seed via initial trusted bootstrap; not production IAM.
    import argparse
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    parser=argparse.ArgumentParser();parser.add_argument('root');parser.add_argument('recipient_public');a=parser.parse_args()
    s,f,k,k2,r,g=fixture(a.root);g.recipient_key=Ed25519PublicKey.from_public_bytes(bytes.fromhex(a.recipient_public))
    try:
        for line in sys.stdin:
            try:msg=json.loads(line);out=g.dispatch(msg)
            except ValueError:out={'state':'REFUSED'}
            print(json.dumps(out),flush=True)
    finally:f.close();s.close()
