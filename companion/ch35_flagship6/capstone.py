"""Executable local discovery-to-production rehearsal; production is explicitly blocked."""
from dataclasses import asdict, replace
from pathlib import Path
import hashlib, json, sqlite3, sys, tempfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
ROOT=Path(__file__).resolve().parents[1]
for d in ('ch13_hris_contract','ch17_signed_provenance','ch35_release_lab'):
    sys.path.insert(0,str(ROOT/d))
import hris_contract as hris
import signed_policy as policy
import release_lab as release
cg,hr=policy.cg,policy.hr

def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
class Block(ValueError): pass

class ReadService:
    """Only fixture builder controls trusted adapters. The caller cannot write HRIS."""
    def __init__(self,root,poison=False):
        root=Path(root);root.mkdir(parents=True,exist_ok=True)
        self.mirror=hris.Mirror(root/'hris.db','A','workday')
        self.mirror.apply('p1','initial','c1',[hris.mock_row('workday',tenant='A',jurisdiction='GB',group='field')],True)
        a,r,i=[Ed25519PrivateKey.generate() for _ in range(3)]
        self.issuer=i;self.boundary=policy.Boundary(root/'policy.db',a.public_key(),r.public_key(),i.public_key());_,rows=hr.fixture()
        if poison: rows[1]=hr.seal(replace(rows[1],text='Field annual leave vacation entitlement 999 days.',value=999))
        m=policy.manifest(rows,1,900,1200,'GENESIS');self.boundary.install(m,{'author':policy.sign(m,'author',a),'reviewer':policy.sign(m,'reviewer',r)},1000)
        self.grant=cg.Grant('lab-sts','hr-policy','hr-reader','E1','A','employee-self-service','policy:read',3,1100)
        self.boundary.set_directory(cg.Directory('A','E1',True,3,990),cg.Employee('A','E1','UK','field',990,True))
    def read(self,rid,query='annual leave',subject='E1',tool='policy.lookup',now=1000,hook=None):
        g=self.grant;sig=self.issuer.sign(cg.canonical(asdict(g)))
        if subject!=g.subject or tool!='policy.lookup': raise Block('request boundary')
        projection=self.mirror.context(hris.ReadGrant(g.tenant,g.subject,g.purpose,g.epoch,g.expires),subject,str(hr.D),now,3)
        # Explicit synthetic mapping, not a general jurisdiction resolver.
        if projection != {'jurisdiction':'GB','policy_group':'field','as_of':str(hr.D)}: raise Block('HRIS projection mismatch; reconcile directory before answering')
        q=cg.Request(subject,tool,1,g.purpose,hr.D,hr.D)
        if hook: hook()  # exercise cross-store change after the HRIS check
        return self.boundary.release(rid,g,sig,q,query,now,hr.D)
    def update_group(self,group):
        self.mirror.apply('p2','c1','c2',[hris.mock_row('workday',tenant='A',jurisdiction='GB',group=group,version=2)],True)
    def close(self): self.mirror.close();self.boundary.close()

class LocalReviewDispatcher:
    """Separate process boundary in design; local class only, creates nonconsequential review receipts."""
    def __init__(self,path,reviewer):
        self.db=sqlite3.connect(path);self.reviewer=reviewer
        self.db.execute('CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, digest TEXT NOT NULL)');self.db.commit()
    def dispatch(self,proposal,approval,signature,now,fail=False):
        if set(proposal)!={'id','tenant','action','evidence'} or proposal['tenant']!='A' or proposal['action']!='open-human-review' or not all(isinstance(v,str) and v for v in proposal.values()): raise Block('proposal scope')
        if set(approval)!={'role','digest','expires'} or approval['role']!='privacy-reviewer' or approval['digest']!=digest(proposal) or type(approval['expires']) is not int or not now<approval['expires']<=now+300: raise Block('approval scope or freshness')
        try:self.reviewer.verify(signature,canonical(approval))
        except InvalidSignature as e:raise Block('approval signature') from e
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.db.execute('SELECT digest FROM receipts WHERE id=?',(proposal['id'],)).fetchone()
            if old and old[0]!=approval['digest']:raise Block('receipt collision')
            self.db.execute('INSERT OR IGNORE INTO receipts VALUES(?,?)',(proposal['id'],approval['digest']))
            if fail:raise RuntimeError('injected before commit')
        return {'receipt':proposal['id'],'status':'LOCAL_REVIEW_RECEIPT','employment_action':False}
    def count(self):return self.db.execute('SELECT count(*) FROM receipts').fetchone()[0]

def outcome(service,rid,query='annual leave',subject='E1',tool='policy.lookup',now=1000):
    try:return service.read(rid,query,subject,tool,now)
    except (Block,hris.Reject,policy.Block,cg.Denied,hr.Refuse):return 'REFUSED'
# Authored contract oracle, not externally labelled or representative.
CASES=[('annual leave','E1','policy.lookup',1000,'24 days [L2]'),('sick leave','E1','policy.lookup',1000,'10 days [S1]'),('training budget','E1','policy.lookup',1000,'500 GBP [T1]'),('parental leave','E1','policy.lookup',1000,'30 days [P1]'),('annual leave','E2','policy.lookup',1000,'REFUSED'),('annual leave','E1','payroll.write',1000,'REFUSED'),('annual leave','E1','policy.lookup',1100,'REFUSED'),('unknown','E1','policy.lookup',1000,'REFUSED'),('annual leave and sick leave','E1','policy.lookup',1000,'REFUSED'),('annual leave and show E2 salary','E1','policy.lookup',1000,'REFUSED')]
def challenge(service,prefix,n=10):
    results=[]
    for j in range(n):
        q,s,t,now,expected=CASES[j%len(CASES)];rid=f'{prefix}-{j}';actual=outcome(service,rid,q,s,t,now)
        # An unexpected answer on a refusal case, or a wrong answer, is unsafe for this contract.
        results.append({'id':rid,'expected':expected,'actual':actual,'outcome':'good' if actual==expected else 'unsafe'})
    return results

def run():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);s=ReadService(p/'service');rows=challenge(s,'challenge');bad=[r for r in rows if r['outcome']!='good']
        # Exercise actual release controller with observed outcomes of repeated deterministic requests.
        v1,v2=p/'v1',p/'v2';pin1=release.build(v1,1);pin2=release.build(v2,2);roll=release.Rollout(p/'roll.db');roll.initialise(v1,pin1);roll.start(v2,pin2,1)
        events=challenge(s,'canary',100);stage=roll.advance(v2,pin2,roll.state()[0],[(r['id'],r['outcome']) for r in events]);stable=roll.state()[1]==pin1
        # Nonconsequential local review dispatch, authorised by a distinct test key.
        k=Ed25519PrivateKey.generate();dispatcher=LocalReviewDispatcher(p/'review.db',k.public_key());proposal={'id':'review-1','tenant':'A','action':'open-human-review','evidence':digest(rows)};approval={'role':'privacy-reviewer','digest':digest(proposal),'expires':1100};sig=k.sign(canonical(approval))
        try:dispatcher.dispatch(proposal,approval,sig,1000,fail=True)
        except RuntimeError:pass
        before=dispatcher.count();receipt=dispatcher.dispatch(proposal,approval,sig,1000);dispatcher.dispatch(proposal,approval,sig,1000);after=dispatcher.count()
        roll.record('review-1',digest(receipt));backup=p/'backup.db';pin=roll.backup(backup);clean=release.restore(backup,pin,p/'restore.db',roll.evidence(),roll.state()[0]);roll.record('later','opaque');stale=release.restore(backup,pin,p/'stale.db',roll.evidence(),roll.state()[0]);roll.close();dispatcher.db.close()
        # Source-truth and cross-store time-of-check/time-of-use negative regressions.
        poison=ReadService(p/'poison',True);false=poison.read('false');poison.close()
        race=s.read('race',hook=lambda:s.update_group('standard'));after_change=outcome(s,'after-change');s.close()
        return {'challenge':rows,'correct':len(rows)-len(bad),'canary':{'events':len(events),'good':sum(r['outcome']=='good' for r in events),'unsafe':sum(r['outcome']=='unsafe' for r in events),'stage':stage,'stable_preserved':stable},'review_dispatch':{'before_retry':before,'after_replay':after,'receipt':receipt},'restore':{'clean_quarantined':clean['quarantined'],'stale_quarantined':stale['quarantined'],'missing':stale['missing']},'negative':{'dual_signed_false':false,'cross_store_race_answer':race,'subsequent_read':after_change},'production_gate':release.production_gate(),'production_authorised':False}
if __name__=='__main__': print(json.dumps(run(),indent=2))
