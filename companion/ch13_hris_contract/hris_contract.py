"""Synthetic read-only HRIS adapters. No network, credentials, or vendor API compatibility claim."""
from dataclasses import dataclass
from datetime import date
import hashlib, json, sqlite3

class Reject(ValueError): pass

def canonical(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()

# Authored mock aliases, not vendor field names or wire formats.
ALIASES = {
    'workday': ('worker_ref','company_ref','valid_from','valid_to','revision','region','group','state'),
    'successfactors': ('person_ref','tenant_ref','start','end','sequence','country','policy_group','status'),
    'oracle': ('assignment_ref','enterprise_ref','effective_start','effective_end','version','jurisdiction','group_code','status'),
    'servicenow': ('subject_ref','domain_ref','from_date','to_date','record_version','region','service_group','state'),
}
FIELDS=('subject','tenant','start','end','version','jurisdiction','group','state')

def normalize(source, row, tenant):
    if source not in ALIASES: raise Reject('unknown source')
    fields=ALIASES[source]
    if set(row)!=set(fields): raise Reject('schema drift: unexpected or missing fields')
    r=dict(zip(FIELDS,(row[f] for f in fields)))
    if not all(isinstance(r[k],str) and r[k] and len(r[k])<=128 for k in FIELDS if k!='version'): raise Reject('field type')
    if r['tenant']!=tenant: raise Reject('tenant')
    if type(r['version']) is not int or r['version']<1: raise Reject('version')
    try:
        start,end=date.fromisoformat(r['start']),date.fromisoformat(r['end'])
    except ValueError as e: raise Reject('date') from e
    if not start<end: raise Reject('interval')
    if r['state'] not in ('active','inactive'): raise Reject('state')
    return r

@dataclass(frozen=True)
class ReadGrant:
    tenant:str
    subject:str
    purpose:str
    epoch:int
    expires:int

class Mirror:
    """Trusted local store; adapter inputs and read grants assumed authenticated upstream."""
    def __init__(self,path,tenant,source):
        if source not in ALIASES: raise Reject('unknown source')
        self.db=sqlite3.connect(path);self.tenant=tenant;self.source=source
        self.db.executescript('''CREATE TABLE IF NOT EXISTS feed(tenant TEXT, source TEXT, cursor TEXT, generation INTEGER, ready INTEGER, PRIMARY KEY(tenant,source));
        CREATE TABLE IF NOT EXISTS rows(tenant TEXT, source TEXT, subject TEXT, start TEXT, version INTEGER, body TEXT, PRIMARY KEY(tenant,source,subject,start));
        CREATE TABLE IF NOT EXISTS receipts(tenant TEXT,source TEXT,page TEXT,body_hash TEXT, PRIMARY KEY(tenant,source,page));''')
        with self.db:self.db.execute('INSERT OR IGNORE INTO feed VALUES(?,?,?,0,0)',(tenant,source,'initial'))
    def status(self):return self.db.execute('SELECT cursor,generation,ready FROM feed WHERE tenant=? AND source=?',(self.tenant,self.source)).fetchone()
    def apply(self,page_id,expected_cursor,next_cursor,rows,terminal=False,fail=False):
        if not all(type(x) is str and 0<len(x)<=128 for x in (page_id,expected_cursor,next_cursor)) or next_cursor==expected_cursor:raise Reject('cursor')
        if type(terminal) is not bool:raise Reject('terminal')
        norm=[normalize(self.source,r,self.tenant) for r in rows]
        h=digest([expected_cursor,next_cursor,norm,terminal])
        self.db.execute('BEGIN IMMEDIATE')
        try:
            old=self.db.execute('SELECT body_hash FROM receipts WHERE tenant=? AND source=? AND page=?',(self.tenant,self.source,page_id)).fetchone()
            if old:
                if old[0]!=h:raise Reject('page collision')
                self.db.rollback();return 'replayed'
            cursor,generation,ready=self.status()
            if cursor!=expected_cursor:raise Reject('stale cursor')
            for r in norm:
                key=(self.tenant,self.source,r['subject'],r['start'])
                previous=self.db.execute('SELECT version,body FROM rows WHERE tenant=? AND source=? AND subject=? AND start=?',key).fetchone()
                body=canonical(r).decode()
                if previous and previous[0]>r['version']:raise Reject('stale row')
                if previous and previous[0]==r['version'] and previous[1]!=body:raise Reject('version collision')
                self.db.execute('INSERT OR REPLACE INTO rows VALUES(?,?,?,?,?,?)',(*key,r['version'],body))
            self.db.execute('INSERT INTO receipts VALUES(?,?,?,?)',(self.tenant,self.source,page_id,h))
            self.db.execute('UPDATE feed SET cursor=?,generation=?,ready=? WHERE tenant=? AND source=?',(next_cursor,generation+int(terminal),int(terminal),self.tenant,self.source))
            if fail:raise RuntimeError('injected before commit')
            self.db.commit();return 'committed'
        except BaseException:
            self.db.rollback();raise
    def context(self,grant,subject,asof,now,current_epoch):
        if (grant.tenant,grant.subject,grant.purpose,grant.epoch)!=(self.tenant,subject,'employee-self-service',current_epoch) or not now<grant.expires:raise Reject('scope or expiry')
        if not self.status()[2]:raise Reject('incomplete sync')
        if self.source=='servicenow':raise Reject('ticket source is not authoritative for employee attributes')
        try:d=date.fromisoformat(asof)
        except ValueError as e:raise Reject('date') from e
        rows=[json.loads(x[0]) for x in self.db.execute('SELECT body FROM rows WHERE tenant=? AND source=? AND subject=?',(self.tenant,self.source,subject))]
        matches=[r for r in rows if date.fromisoformat(r['start'])<=d<date.fromisoformat(r['end'])]
        if len(matches)!=1 or matches[0]['state']!='active':raise Reject('missing, inactive or overlapping assignment')
        r=matches[0]
        # No ID, salary, free text, token or vendor row in the model-facing projection.
        return {'jurisdiction':r['jurisdiction'],'policy_group':r['group'],'as_of':asof}
    def close(self):self.db.close()

def proposal(context,request):
    if set(context)!={'jurisdiction','policy_group','as_of'} or set(request)!={'type','reason_code'} or request['type']!='review-policy-group' or request['reason_code'] not in ('employee-dispute','source-discrepancy'):raise Reject('proposal contract')
    return {'status':'review-required','intent_digest':digest([context,request]),'dispatch_authorised':False}

def mock_row(source,**kw):
    row=dict(subject='E1',tenant='T1',start='2026-01-01',end='2027-01-01',version=1,jurisdiction='GB',group='standard',state='active');row.update(kw)
    return dict(zip(ALIASES[source],(row[k] for k in FIELDS)))
