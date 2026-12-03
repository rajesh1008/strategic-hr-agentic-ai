"""Local deployment, staged release and restore experiment. Not a cloud controller."""
import hashlib, json, sqlite3, subprocess, sys, time, shutil
from contextlib import closing, contextmanager
from pathlib import Path

class Reject(ValueError): pass

def encode(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(data): return hashlib.sha256(data).hexdigest()
def filehash(p): return digest(Path(p).read_bytes())

FILES=('worker.py','config.json')
STAGES=(0,10,50,100)

def build(root,version,ready=True):
    if type(version) is not int or version<1 or type(ready) is not bool: raise Reject('configuration')
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(Path(__file__).with_name('worker.py'),root/'worker.py')
    config={'environment':'isolated-lab','read_only':True,'schema':1,'version':version,'ready':ready}
    (root/'config.json').write_bytes(encode(config))
    manifest={'files':{f:filehash(root/f) for f in FILES},'version':version}
    (root/'manifest.json').write_bytes(encode(manifest))
    return digest(encode(manifest))

def verify(root,pinned):
    root=Path(root)
    if root.is_symlink() or {p.name for p in root.iterdir()}!={*FILES,'manifest.json'}: raise Reject('artifact shape')
    if any(p.is_symlink() or not p.is_file() for p in root.iterdir()): raise Reject('artifact shape')
    m=json.loads((root/'manifest.json').read_bytes())
    if digest(encode(m))!=pinned or set(m)!= {'files','version'} or set(m['files'])!=set(FILES): raise Reject('manifest mismatch')
    if any(filehash(root/f)!=m['files'][f] for f in FILES): raise Reject('file digest mismatch')
    c=json.loads((root/'config.json').read_bytes())
    if set(c)!= {'environment','read_only','schema','version','ready'} or c['environment']!='isolated-lab' or c['read_only'] is not True or type(c['schema']) is not int or c['schema']!=1 or type(c['version']) is not int or c['version']!=m['version'] or type(c['ready']) is not bool: raise Reject('environment/schema configuration')
    return c

def probe(root,pinned):
    c=verify(root,pinned)
    try:
        p=subprocess.run([sys.executable,'-I',str(Path(root).resolve()/'worker.py'),str(Path(root).resolve()/'config.json')],capture_output=True,text=True,timeout=3,check=True)
        result=json.loads(p.stdout)
    except (subprocess.SubprocessError,ValueError) as e: raise Reject('readiness failed') from e
    if result!={'version':c['version'],'ready':True,'schema':1,'operation':'synthetic-read'}: raise Reject('unexpected readiness')
    return result

def production_gate():
    # The previous actual regression suites are negative acceptance evidence.
    return {'r42_unknown_proposals':'FAIL','r49_dual_signed_false_source':'FAIL','production_allowed':False}

class Rollout:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None,timeout=5)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), generation INTEGER NOT NULL, stable TEXT NOT NULL, candidate TEXT, stage INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(generation INTEGER PRIMARY KEY, event TEXT NOT NULL, evidence TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS canary_events(id TEXT PRIMARY KEY);''')
    def close(self): self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try: yield;self.db.execute('COMMIT')
        except BaseException: self.db.execute('ROLLBACK');raise
    def state(self): return self.db.execute('SELECT generation,stable,candidate,stage FROM state WHERE id=1').fetchone()
    def _audit(self,g,event,evidence): self.db.execute('INSERT INTO audit VALUES(?,?,?)',(g,event,encode(evidence).decode()))
    def initialise(self,root,pinned):
        proof=probe(root,pinned)
        with self.tx():
            if self.state() is not None: raise Reject('already initialised')
            self.db.execute('INSERT INTO state VALUES(1,1,?,NULL,0)',(pinned,));self._audit(1,'initialise',proof)
    def start(self,root,pinned,expected,target='isolated-lab'):
        if target!='isolated-lab': raise Reject('production blocked; negative release gates')
        proof=probe(root,pinned)
        with self.tx():
            g,s,c,stage=self.state()
            if g!=expected or c is not None or pinned==s: raise Reject('stale or conflicting candidate')
            self.db.execute('UPDATE state SET generation=?, candidate=?, stage=0 WHERE id=1',(g+1,pinned));self._audit(g+1,'stage',proof)
    def advance(self,root,pinned,expected,events):
        # Authored evaluation events, not live traffic. Exact distinct request IDs.
        probe(root,pinned)
        if any(type(i) is not str or not i or outcome not in ('good','timeout','unsafe') for i,outcome in events): raise Reject('invalid events')
        if len({i for i,_ in events})!=len(events) or len(events)<100: raise Reject('duplicate or insufficient samples')
        good=sum(o=='good' for _,o in events);unsafe=sum(o=='unsafe' for _,o in events)
        proof={'events':len(events),'good':good,'unsafe':unsafe,'event_digest':digest(encode(events))}
        with self.tx():
            g,s,c,stage=self.state()
            if g!=expected or c!=pinned or stage not in STAGES[:-1]: raise Reject('stale candidate')
            try: self.db.executemany('INSERT INTO canary_events VALUES(?)',[(i,) for i,_ in events])
            except sqlite3.IntegrityError as e: raise Reject('replayed canary event') from e
            if unsafe or good*100<99*len(events):
                self.db.execute('UPDATE state SET generation=?,candidate=NULL,stage=0 WHERE id=1',(g+1,));self._audit(g+1,'rollback',proof);return 'rollback'
            nxt=STAGES[STAGES.index(stage)+1]
            if nxt==100:
                self.db.execute('UPDATE state SET generation=?,stable=?,candidate=NULL,stage=0 WHERE id=1',(g+1,c));self._audit(g+1,'promote-lab',proof);return 'promote-lab'
            self.db.execute('UPDATE state SET generation=?,stage=? WHERE id=1',(g+1,nxt));self._audit(g+1,'advance',proof);return f'{nxt}%'
    def record(self,id,body):
        with self.tx():
            old=self.db.execute('SELECT body FROM receipts WHERE id=?',(id,)).fetchone()
            if old:
                if old[0]!=body: raise Reject('receipt collision')
                return
            self.db.execute('INSERT INTO receipts VALUES(?,?)',(id,body))
    def evidence(self): return dict(self.db.execute('SELECT id,body FROM receipts ORDER BY id'))
    def backup(self,path):
        p=Path(path)
        if p.exists(): raise Reject('backup exists')
        with closing(sqlite3.connect(p)) as dest: self.db.backup(dest)
        return filehash(p)

def restore(backup,pinned,dest,expected_receipts,minimum_generation):
    """Restore in isolation; never overwrite live state; external journal is a trusted input."""
    backup,dest=Path(backup),Path(dest)
    if dest.exists() or filehash(backup)!=pinned: raise Reject('restore destination or digest')
    start=time.monotonic_ns();shutil.copyfile(backup,dest)
    if filehash(dest)!=pinned: raise Reject('copied backup digest mismatch')
    with closing(sqlite3.connect(f'file:{dest.resolve()}?mode=ro',uri=True)) as db:
        integrity=db.execute('PRAGMA integrity_check').fetchone()[0]
        generation=db.execute('SELECT generation FROM state WHERE id=1').fetchone()[0]
        actual=dict(db.execute('SELECT id,body FROM receipts ORDER BY id'))
    missing=sorted(set(expected_receipts)-set(actual));extra=sorted(set(actual)-set(expected_receipts));mismatch=sorted(k for k in set(actual)&set(expected_receipts) if actual[k]!=expected_receipts[k])
    return {'integrity':integrity,'generation':generation,'missing':missing,'extra':extra,'mismatch':mismatch,'quarantined':integrity!='ok' or generation<minimum_generation or bool(missing or extra or mismatch),'local_restore_ms':(time.monotonic_ns()-start)/1e6}

def authored(n=100,bad=None,prefix='q'): return [(f'{prefix}{i}',bad if i==0 and bad else 'good') for i in range(n)]
