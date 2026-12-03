"""Synthetic catalogue-only publication; no HRIS or employee mutation.
Local SQLite stores simulate two separately administered services. Public keys are
provisioned out of band; caller identity is simulated, not a network credential.
"""
from __future__ import annotations
import json, hashlib, sqlite3, re
from contextlib import contextmanager
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

class Denied(ValueError): pass
class Uncertain(RuntimeError): pass

def canonical(value):
    # Closed schema below; no floats, duplicate JSON keys, or arbitrary objects.
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
def digest(value): return hashlib.sha256(canonical(value)).hexdigest()
def token(s): return isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9:_-]{1,96}',s) is not None

def validate(p):
    if not isinstance(p,dict) or set(p)!={'catalogue','base','version','rows','origin','evidence'}: raise Denied('closed schema')
    if p['catalogue']!='hartwell-skills' or type(p['base']) is not int or type(p['version']) is not int or p['base']<0 or p['version']!=p['base']+1: raise Denied('version')
    # This pilot accepts only steward-authored, independently reviewed catalogue changes.
    # It has no route for model-generated candidates, employee evidence or selection.
    if p['origin']!='steward-reviewed' or not token(p['evidence']): raise Denied('origin/evidence')
    if not isinstance(p['rows'],list) or not 1<=len(p['rows'])<=100: raise Denied('rows')
    seen=set()
    for row in p['rows']:
        if not isinstance(row,dict) or set(row)!={'job','skill','level'} or not token(row['job']) or not row['job'].startswith('job:') or not token(row['skill']) or not row['skill'].startswith('skill:') or type(row['level']) is not int or not 1<=row['level']<=4: raise Denied('row schema')
        k=(row['job'],row['skill'])
        if k in seen: raise Denied('duplicate requirement')
        seen.add(k)
    return digest(p)

def envelope(p, request_id, key_id, expires):
    if not token(request_id) or not token(key_id) or type(expires) is not int: raise Denied('envelope')
    return {'purpose':'catalogue-publish-v1','request_id':request_id,'key_id':key_id,'expires':expires,'payload_sha256':validate(p),'catalogue':p['catalogue'],'base':p['base'],'version':p['version']}

@contextmanager
def transaction(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback(); raise

class Target:
    """Separate durable target: CAS + receipt committed together, keyed by request ID."""
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None,timeout=5)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS head(id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER, payload TEXT);
        INSERT OR IGNORE INTO head VALUES(1,0,NULL);
        CREATE TABLE IF NOT EXISTS receipt(request_id TEXT PRIMARY KEY, hash TEXT, version INTEGER);''')
    def receipt(self,rid):
        x=self.db.execute('SELECT hash,version FROM receipt WHERE request_id=?',(rid,)).fetchone()
        return None if x is None else {'request_id':rid,'payload_sha256':x[0],'version':x[1]}
    def readback(self):
        v,p=self.db.execute('SELECT version,payload FROM head WHERE id=1').fetchone()
        return {'version':v,'payload_sha256':None if p is None else digest(json.loads(p))}
    def apply(self,principal,rid,p):
        if principal!='catalogue-dispatcher': raise Denied('target identity')
        h=validate(p)
        with transaction(self.db):
            old=self.receipt(rid)
            if old:
                if old['payload_sha256']!=h: raise Denied('idempotency conflict')
                return old
            if self.readback()['version']!=p['base']: raise Denied('stale base')
            self.db.execute('UPDATE head SET version=?,payload=? WHERE id=1',(p['version'],canonical(p).decode()))
            self.db.execute('INSERT INTO receipt VALUES(?,?,?)',(rid,h,p['version']))
            return self.receipt(rid)

class Publisher:
    def __init__(self,path,target,keys):
        self.target=target; self.keys=dict(keys)
        self.db=sqlite3.connect(path,isolation_level=None,timeout=5)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY,payload TEXT,approval TEXT,signature BLOB,state TEXT);
        CREATE TABLE IF NOT EXISTS revoked(key_id TEXT PRIMARY KEY);''')
    def _check(self,p,a,sig,now):
        if type(now) is not int: raise Denied('clock')
        if a!=envelope(p,a['request_id'],a['key_id'],a['expires']): raise Denied('binding')
        if now>=a['expires']: raise Denied('expired')
        if self.db.execute('SELECT 1 FROM revoked WHERE key_id=?',(a['key_id'],)).fetchone(): raise Denied('revoked')
        try: self.keys[a['key_id']].verify(sig,canonical(a))
        except (KeyError,InvalidSignature,TypeError): raise Denied('signature') from None
    def revoke(self,principal,key_id):
        if principal!='security-admin': raise Denied('revocation identity')
        with transaction(self.db): self.db.execute('INSERT OR IGNORE INTO revoked VALUES(?)',(key_id,))
    def enqueue(self,principal,p,a,sig,now):
        if principal!='catalogue-steward': raise Denied('enqueue identity')
        with transaction(self.db):
            self._check(p,a,sig,now)
            rid=a['request_id']; old=self.db.execute('SELECT payload,approval,signature FROM outbox WHERE id=?',(rid,)).fetchone()
            row=(canonical(p).decode(),canonical(a).decode(),sig)
            if old:
                if old!=row: raise Denied('outbox conflict')
                return
            self.db.execute('INSERT INTO outbox VALUES(?,?,?,?,?)',(rid,*row,'pending'))
    def state(self,rid):
        row=self.db.execute('SELECT state FROM outbox WHERE id=?',(rid,)).fetchone()
        return row[0] if row else None
    def dispatch(self,principal,rid,now,fail=None):
        if principal!='catalogue-dispatcher': raise Denied('dispatcher identity')
        # Local revocation and dispatch serialise on this DB; an external system
        # must enforce its own fencing/authorisation at commit for distributed races.
        with transaction(self.db):
            row=self.db.execute('SELECT payload,approval,signature,state FROM outbox WHERE id=?',(rid,)).fetchone()
            if not row: raise Denied('unknown request')
            p,a,sig,state=json.loads(row[0]),json.loads(row[1]),row[2],row[3]
            expected={'request_id':rid,'payload_sha256':validate(p),'version':p['version']}
            receipt=self.target.receipt(rid)
            if receipt is None:
                if state=='confirmed': raise Uncertain('confirmed receipt missing')
                self._check(p,a,sig,now)
                if fail=='before_commit': raise Uncertain('transport failed before target commit')
                receipt=self.target.apply(principal,rid,p)
                if fail=='after_commit': raise Uncertain('response lost after target commit')
            # Receipt replay is read-only, even after revocation or expiry.
            if receipt!=expected: raise Uncertain('receipt mismatch')
            observed=self.target.readback()
            if fail=='bad_readback': observed={'version':p['version'],'payload_sha256':'bad'}
            if observed!={'version':p['version'],'payload_sha256':expected['payload_sha256']}:
                # Later versions require explicit reconciliation, never rollback/rewrite.
                raise Uncertain('readback mismatch or superseded version')
            self.db.execute('UPDATE outbox SET state=? WHERE id=?',('confirmed',rid))
            return receipt
