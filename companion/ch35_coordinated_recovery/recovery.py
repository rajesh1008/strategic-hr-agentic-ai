"""Synthetic coordinated SQLite recovery and document-derived evidence.
No real independent source authority, distributed snapshot, or production release.
"""
from pathlib import Path
from contextlib import closing, contextmanager
from copy import copy
import hashlib, json, sqlite3, sys, re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ch35_recipient_fence'))
import recipient as r
from recipient import Block, canonical, verify, public_bytes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
NAMES=('fence','hris','policy')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def stores(g):return {'fence':g.f.db,'hris':g.f.service.mirror.db,'policy':g.f.service.boundary.db}
def dbpath(c):return c.execute('PRAGMA database_list').fetchone()[2]
@contextmanager
def lock_all(g):
    # All cooperating mutations and reads quiesce; no external operations inside.
    locked=[]
    try:
        for c in stores(g).values():c.execute('BEGIN IMMEDIATE');locked.append(c)
        g.f.epoch() # dirty means incomplete mutation, never snapshot as healthy
        yield
    finally:
        for c in reversed(locked):c.rollback()

def backup(g,target,signer,sequence):
    if type(sequence) is not int or sequence<1:raise Block('sequence')
    target=Path(target);target.mkdir(exist_ok=False)
    with lock_all(g):
        manifest={'schema':'hr-recovery-v1','sequence':sequence,'epoch':g.f.epoch(),'fingerprint':g.f.fingerprint(),'files':{}}
        for name,c in stores(g).items():
            with closing(sqlite3.connect(dbpath(c))) as src, closing(sqlite3.connect(target/(name+'.db'))) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:raise Block('integrity')
            manifest['files'][name]=sha(target/(name+'.db'))
    sig=signer.sign(canonical(manifest));(target/'manifest.json').write_bytes(canonical(manifest));(target/'manifest.sig').write_bytes(sig)
    # The caller must retain the latest digest/sequence outside the recovered system.
    return sequence,hashlib.sha256(canonical(manifest)).hexdigest()

def restore(g,source,target,key,witness):
    source,target=Path(source),Path(target)
    m=json.loads((source/'manifest.json').read_bytes());verify(key,m,(source/'manifest.sig').read_bytes())
    if set(m)!={'schema','sequence','epoch','fingerprint','files'} or m['schema']!='hr-recovery-v1' or set(m['files'])!=set(NAMES):raise Block('manifest schema')
    if (m['sequence'],hashlib.sha256(canonical(m)).hexdigest())!=witness:raise Block('stale or forked recovery set')
    if set(p.name for p in source.iterdir())!={n+'.db' for n in NAMES}|{'manifest.json','manifest.sig'}:raise Block('unexpected inventory')
    for n in NAMES:
        if sha(source/(n+'.db'))!=m['files'][n]:raise Block('database hash mismatch')
    target.mkdir(exist_ok=False)
    # Rebind existing adapter contracts and trusted test keys; never call fixture constructors
    # which would initialise a fresh policy generation and new keys.
    f=copy(g.f);s=copy(f.service);f.service=s;s.mirror=copy(s.mirror);s.boundary=copy(s.boundary)
    h=copy(g);h.f=f;opened=[]
    try:
        for n,obj in [('fence',f),('hris',s.mirror),('policy',s.boundary)]:
            dest=target/(n+'.db');dest.write_bytes((source/(n+'.db')).read_bytes())
            if sha(dest)!=m['files'][n]:raise Block('restore copy mismatch')
            obj.db=sqlite3.connect(dest,isolation_level=None if n!='hris' else '',timeout=5);opened.append(obj.db)
            if obj.db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:raise Block('restore integrity')
        if f.epoch()!=m['epoch'] or f.fingerprint()!=m['fingerprint']:raise Block('inconsistent restore')
        return h
    except BaseException:
        for c in opened:c.close()
        raise

def close(g):g.f.close();g.f.service.close()

# Provisioned source bytes, not a third copy of the fact map. This closed grammar is
# deliberately narrow; do not use it as a general policy-document extractor.
DOC='A|E1|GB|field|2026-12-02|L2|annual leave|24|days\n'
def document(text=DOC):return {'schema':'source-record-v1','document':text,'issued':990,'expires':1050}
class SourceGate(r.RecipientGate):
    def __init__(self,g,source_key,record,signature):
        self.__dict__.update(g.__dict__)
        if public_bytes(source_key) in {public_bytes(self.f.key),public_bytes(self.second_key)}:raise Block('source key overlap')
        self.source_key=source_key;self.record=record;self.source_signature=signature
    def quorum(self,q,answer,now):
        super().quorum(q,answer,now)
        verify(self.source_key,self.record,self.source_signature)
        d=self.record
        if set(d)!={'schema','document','issued','expires'} or d['schema']!='source-record-v1' or not d['issued']<=now<d['expires']:raise Block('source scope')
        match=re.fullmatch(r'A\|E1\|GB\|field\|2026-12-02\|L2\|annual leave\|([1-9][0-9]{0,3})\|days\n',d['document'])
        if not match or r.prior.hr.route(q)!='leave' or answer!=f'{match[1]} days [L2]':raise Block('source document disagreement or unsupported clause')

def run(root):
    root=Path(root);root.mkdir(exist_ok=True)
    l=r.fixture(root/'live');s,f,k,k2,recipient,g=l;signer=Ed25519PrivateKey.generate()
    def invoke(h,op,rid):return h.dispatch(r.request(recipient,op,rid=rid))
    try:
        invoke(g,'stage','one');w1=backup(g,root/'set1',signer,1);invoke(g,'accept','one');invoke(g,'stage','two');w2=backup(g,root/'set2',signer,2)
        h=restore(g,root/'set2',root/'restored',signer.public_key(),w2)
        try:replay=invoke(h,'accept','one');fresh=invoke(h,'accept','two')
        finally:close(h)
        try:restore(g,root/'set1',root/'stale',signer.public_key(),w2);stale='ADMITTED'
        except Block:stale='BLOCKED'
        h=restore(g,root/'set1',root/'old-witness',signer.public_key(),w1)
        try:old_replay=invoke(h,'accept','one')
        finally:close(h)
        return {'latest_consumed_replay':replay,'latest_pending_accept':fresh,'stale_set_current_witness':stale,'stale_set_stale_witness':old_replay,'production_authorised':False}
    finally:close(g)
if __name__=='__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as p:print(json.dumps(run(p),indent=2))
