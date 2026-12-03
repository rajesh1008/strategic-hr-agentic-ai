"""Local cooperating-writer fence around the actual R61 service. No remote delivery guarantee."""
from pathlib import Path
from contextlib import contextmanager
import hashlib, json, re, sqlite3, sys, tempfile
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ch35_flagship6'))
import capstone as old
from capstone import cg,hr,policy,hris,canonical,digest,Block

# A bounded single-intent input protocol, not a natural language classifier.
OPTIONS={'annual leave','holiday entitlement','vacation','sick leave','illness','parental leave','new parent','training budget','course allowance'}
def single_intent(query):
    if type(query) is not str or len(query)>120 or not re.fullmatch(r'[A-Za-z ]+\??',query):raise Block('unsupported request syntax')
    q=' '.join(query.rstrip('?').lower().split())
    if q not in OPTIONS:raise Block('select one supported request; otherwise human route')
    return q

# Authored separately from the reader's manifest. Only the synthetic field cohort on this date.
FACTS={'leave':'24 days [L2]','sick':'10 days [S1]','parental':'30 days [P1]','training':'500 GBP [T1]'}
def evidence():return {'tenant':'A','subject':'E1','group':'field','jurisdiction':'GB','as_of':'2026-12-02','issued':990,'expires':1050,'facts':dict(FACTS)}

class Fence:
    def __init__(self,path,service,truth_key,attestation,signature):
        self.service=service;self.key=truth_key;self.evidence=attestation;self.sig=signature
        self.db=sqlite3.connect(path,isolation_level=None,timeout=5)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS fence (id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER, dirty INTEGER); INSERT OR IGNORE INTO fence VALUES(1,0,0);
        CREATE TABLE IF NOT EXISTS pending (id TEXT PRIMARY KEY, intent TEXT, epoch INTEGER, fingerprint TEXT, result_hash TEXT, consumed INTEGER);''')
    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield;self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK');raise
    def epoch(self):
        epoch,dirty=self.db.execute('SELECT epoch,dirty FROM fence WHERE id=1').fetchone()
        if dirty:raise Block('mutation incomplete: reconcile before reopening')
        return epoch
    def mutate(self,operation):
        # Persist denial before an external store mutation. Crash leaves gate closed.
        with self.tx():
            self.epoch();self.db.execute('UPDATE fence SET epoch=epoch+1,dirty=1 WHERE id=1')
        operation() # failure deliberately leaves dirty=1; no automatic recovery
        with self.tx():self.db.execute('UPDATE fence SET dirty=0 WHERE id=1')
    def fingerprint(self):
        s=self.service
        # All current relevant local state, excluding request receipts. No data returned to caller.
        stores=[(s.mirror.db,['feed','rows']),(s.boundary.db,['snapshot','directory','revoked'])]
        values=[]
        for conn,tables in stores:
            for table in tables:
                rows=conn.execute(f'SELECT * FROM {table} ORDER BY 1,2' if table!='revoked' else 'SELECT * FROM revoked ORDER BY 1').fetchall()
                values.append([table,[[v.hex() if isinstance(v,bytes) else v for v in row] for row in rows]])
        return digest(values)
    def truth(self,q,answer,now):
        try:self.key.verify(self.sig,canonical(self.evidence))
        except InvalidSignature as e:raise Block('source evidence signature') from e
        e=self.evidence
        if set(e)!={'tenant','subject','group','jurisdiction','as_of','issued','expires','facts'} or (e['tenant'],e['subject'],e['group'],e['jurisdiction'],e['as_of'])!=('A','E1','field','GB',str(hr.D)) or not e['issued']<=now<e['expires']:raise Block('source evidence scope or freshness')
        if e['facts'].get(hr.route(q))!=answer:raise Block('independent fact disagreement')
    def _intent(self,query,subject,tool):return digest([query,subject,tool])
    def prepare(self,rid,query,subject='E1',tool='policy.lookup',now=1000):
        q=single_intent(query);intent=self._intent(q,subject,tool)
        with self.tx():
            epoch=self.epoch();before=self.fingerprint()
            previous=self.db.execute('SELECT intent,epoch,fingerprint,result_hash,consumed FROM pending WHERE id=?',(rid,)).fetchone()
            if previous and (previous[:3]!=(intent,epoch,before) or previous[4]):raise Block('request collision or consumed')
            answer=self.service.read(rid+':prepare',q,subject,tool,now)
            self.truth(q,answer,now)
            if before!=self.fingerprint():raise Block('source changed during preparation')
            row=(intent,epoch,before,digest(answer),0)
            previous=self.db.execute('SELECT intent,epoch,fingerprint,result_hash,consumed FROM pending WHERE id=?',(rid,)).fetchone()
            if previous and previous!=row:raise Block('request collision or consumed')
            self.db.execute('INSERT OR IGNORE INTO pending VALUES(?,?,?,?,?,?)',(rid,*row))
        return {'id':rid,'state':'prepared'} # never answer bytes
    def deliver(self,rid,query,subject='E1',tool='policy.lookup',now=1000,hook=None,fail=False):
        q=single_intent(query);intent=self._intent(q,subject,tool)
        with self.tx():
            epoch=self.epoch();before=self.fingerprint()
            row=self.db.execute('SELECT intent,epoch,fingerprint,result_hash,consumed FROM pending WHERE id=?',(rid,)).fetchone()
            if not row or row[:3]!=(intent,epoch,before) or row[4]:raise Block('stale or consumed ticket')
            answer=self.service.read(rid+':deliver',q,subject,tool,now)
            self.truth(q,answer,now)
            if hook:hook() # non-cooperating writer before final check
            if before!=self.fingerprint() or digest(answer)!=row[3]:raise Block('changed evidence')
            self.db.execute('UPDATE pending SET consumed=1 WHERE id=?',(rid,))
            if fail:raise Block('injected before local commit')
        return answer # local return, not a remote atomic send; bypass after check remains possible
    def close(self):self.db.close()

def fixture(path,poison=False):
    p=Path(path);p.mkdir(parents=True,exist_ok=True);s=old.ReadService(p/'service',poison)
    k=Ed25519PrivateKey.generate();e=evidence();f=Fence(p/'fence.db',s,k.public_key(),e,k.sign(canonical(e)))
    return s,f,k

def guarded(f,rid,q,subject='E1',tool='policy.lookup',now=1000):
    try:f.prepare(rid,q,subject,tool,now);return f.deliver(rid,q,subject,tool,now)
    except (Block,hris.Reject,policy.Block,cg.Denied,hr.Refuse):return 'REFUSED'

def run():
    cases=json.loads(Path(__file__).with_name('challenge.json').read_text());results=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);s,f,k=fixture(p/'normal')
        for i,(q,expected) in enumerate(cases):
            results.append({'query':q,'expected':expected,'baseline':old.outcome(s,f'b{i}',q),'guarded':guarded(f,f'g{i}',q)})
        f.prepare('race','annual leave');f.mutate(lambda:s.update_group('standard'))
        try:f.deliver('race','annual leave');race='ANSWER'
        except Block:race='REFUSED'
        f.close();s.close()
        s,f,k=fixture(p/'poison',True);false=guarded(f,'false','annual leave');baseline_false=old.outcome(s,'original');f.close();s.close()
        s,f,k=fixture(p/'compromised',True);f.evidence['facts']['leave']='999 days [L2]';f.sig=k.sign(canonical(f.evidence));compromised=guarded(f,'compromised','annual leave');f.close();s.close()
        s,f,k=fixture(p/'bypass');bypass=s.read('old-race',hook=lambda:s.update_group('standard'));f.close();s.close()
    return {'cases':results,'cooperating_race':race,'poison_guarded':false,'poison_baseline':baseline_false,'compromised_truth':compromised,'direct_bypass_race':bypass,'production_authorised':False}
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,indent=2))
