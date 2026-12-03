"""Local, synthetic policy provenance and release boundary. Not production IAM/TUF."""
from dataclasses import asdict, replace
from datetime import date
from hashlib import sha256
import json, sqlite3
from contextlib import contextmanager
from pathlib import Path
import sys
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
# Keep the earlier labs byte-preserved; import their actual functions.
ROOT=Path(__file__).resolve().parents[1]
for d in ('ch13_context_gate','ch17_grounded_retrieval'):
    sys.path.insert(0,str(ROOT/d))
import context_gate as cg
import hr_retrieval as hr

class Block(ValueError): pass

def encode(obj):
    # Restricted Python JSON profile, not RFC 8785 interoperability.
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')

def hashobj(obj): return sha256(encode(obj)).hexdigest()

def row(p):
    return {**asdict(p),**{k:str(getattr(p,k)) for k in ('effective','until','recorded')}}

def manifest(rows,generation,issued,expires,previous):
    return {'schema':'hr.policy.snapshot.v1','purpose':'employee-self-service','generation':generation,
            'issued':issued,'expires':expires,'previous':previous,'rows':[row(p) for p in sorted(rows,key=lambda p:p.key)]}

def sign(m,role,key): return key.sign(encode({'role':role,'manifest':m}))

def keybytes(k): return k.public_bytes(Encoding.Raw,PublicFormat.Raw)

class Boundary:
    """Only trusted control plane may call install, set_directory, revoke.
    All mutations and release receipts serialised in one local database.
    No claim of remote delivery atomicity or untrusted-storage rollback protection.
    """
    def __init__(self,path,author,reviewer,issuer):
        if keybytes(author)==keybytes(reviewer): raise Block('distinct keys required')
        self.keys={'author':author,'reviewer':reviewer}; self.issuer=issuer
        self.db=sqlite3.connect(path,isolation_level=None,timeout=5)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS snapshot (singleton INTEGER PRIMARY KEY CHECK(singleton=1), generation INTEGER NOT NULL, digest TEXT NOT NULL, body BLOB NOT NULL, author BLOB NOT NULL, reviewer BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS revoked (role TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS directory (tenant TEXT, subject TEXT, body TEXT NOT NULL, PRIMARY KEY(tenant,subject));
        CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, intent TEXT NOT NULL, snapshot TEXT NOT NULL, answer_hash TEXT NOT NULL, proof TEXT NOT NULL);''')
    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK');raise
    def _check(self,m,signatures,now):
        if set(m)!={'schema','purpose','generation','issued','expires','previous','rows'} or m['schema']!='hr.policy.snapshot.v1' or m['purpose']!='employee-self-service': raise Block('schema or purpose')
        if any(type(m[k]) is not int for k in ('generation','issued','expires')) or m['generation']<1 or not m['issued']<=now<m['expires'] or m['expires']-m['issued']>3600: raise Block('manifest time or generation')
        if set(signatures)!=set(self.keys): raise Block('both signatures required')
        if self.db.execute('SELECT role FROM revoked').fetchone():raise Block('revoked signer')
        for role,key in self.keys.items():
            try:key.verify(signatures[role],encode({'role':role,'manifest':m}))
            except InvalidSignature as e: raise Block('invalid signature') from e
        rows=[];seen=set()
        for d in m['rows']:
            if not isinstance(d,dict) or set(d)!=set(hr.Passage.__dataclass_fields__):raise Block('row schema')
            if type(d['priority']) is not int or type(d['value']) is not int or type(d['reviewed']) is not bool:raise Block('row types')
            try:p=hr.Passage(**{**d,**{k:date.fromisoformat(d[k]) for k in ('effective','until','recorded')}})
            except (TypeError,ValueError) as e:raise Block('row date') from e
            if p.key in seen or p.effective>=p.until or hr.seal(p).digest!=p.digest:raise Block('row duplicate, date or digest')
            seen.add(p.key);rows.append(p)
        return rows
    def install(self,m,sigs,now):
        with self.tx():
            self._check(m,sigs,now)
            old=self.db.execute('SELECT generation,digest FROM snapshot').fetchone()
            expected=(1,'GENESIS') if old is None else (old[0]+1,old[1])
            if (m['generation'],m['previous'])!=expected:raise Block('rollback, gap or wrong parent')
            self.db.execute('INSERT OR REPLACE INTO snapshot VALUES(1,?,?,?,?,?)',(m['generation'],hashobj(m),encode(m),sigs['author'],sigs['reviewer']))
    def set_directory(self,d,e):
        if (d.tenant,d.employee)!=(e.tenant,e.employee):raise Block('directory identity')
        with self.tx():
            old=self.db.execute('SELECT body FROM directory WHERE tenant=? AND subject=?',(d.tenant,d.employee)).fetchone()
            if old:
                prev=json.loads(old[0]);pd=prev['directory'];pe=prev['employee']
                if d.epoch<pd['epoch'] or d.observed<pd['observed'] or e.observed<pe['observed']:raise Block('directory rollback')
                changed=(d.active,e.active,e.jurisdiction,e.policy_group)!=(pd['active'],pe['active'],pe['jurisdiction'],pe['policy_group'])
                if changed and d.epoch<=pd['epoch']:raise Block('attribute change requires epoch')
            self.db.execute('INSERT OR REPLACE INTO directory VALUES(?,?,?)',(d.tenant,d.employee,encode({'directory':asdict(d),'employee':asdict(e)}).decode()))
    def revoke(self,role):
        if role not in self.keys:raise Block('unknown role')
        with self.tx():self.db.execute('INSERT OR IGNORE INTO revoked VALUES(?)',(role,))
    def release(self,id,g,signature,request,query,now,today,fail=False):
        with self.tx():
            stored=self.db.execute('SELECT generation,digest,body,author,reviewer FROM snapshot').fetchone()
            if not stored:raise Block('no manifest')
            generation,digest,body,a,r=stored;m=json.loads(body)
            if m['generation']!=generation or hashobj(m)!=digest:raise Block('snapshot mismatch')
            rows=self._check(m,{'author':a,'reviewer':r},now)
            directory=self.db.execute('SELECT body FROM directory WHERE tenant=? AND subject=?',(g.tenant,g.subject)).fetchone()
            if not directory:raise Block('no directory')
            data=json.loads(directory[0]);d=cg.Directory(**data['directory']);e=cg.Employee(**data['employee'])
            # Reuse R47 for exact identity, purpose, temporal scope and precedence.
            topic=hr.route(query)
            ps=[cg.Policy(p.key,p.jurisdiction,p.group,p.effective,p.until,p.recorded,p.priority,p.text,p.reviewed) for p in rows if p.tenant==e.tenant and p.topic==topic]
            ctx,proof=cg.admit(g,signature,self.issuer,d,e,request,ps,now,today)
            scope=hr.Scope(e.tenant,e.jurisdiction,e.policy_group,request.purpose,request.event,request.knowledge)
            p,_=hr.search(rows,scope,query,today)
            if p.key!=ctx['policy'] or p.text!=ctx['excerpt']:raise Block('admission disagreement')
            answer=hr.verify_claim(hr.claim(p),p)
            intent=hashobj({'grant':asdict(g),'request':{**asdict(request),'event':str(request.event),'knowledge':str(request.knowledge)},'query':query})
            receipt=(intent,digest,hashobj(answer),proof)
            previous=self.db.execute('SELECT intent,snapshot,answer_hash,proof FROM receipts WHERE id=?',(id,)).fetchone()
            if previous and previous!=receipt:raise Block('receipt collision or evidence changed')
            self.db.execute('INSERT OR IGNORE INTO receipts VALUES(?,?,?,?,?)',(id,*receipt))
            if fail:raise Block('injected before commit')
        return answer
    def count(self):return self.db.execute('SELECT count(*) FROM receipts').fetchone()[0]
    def close(self):self.db.close()
