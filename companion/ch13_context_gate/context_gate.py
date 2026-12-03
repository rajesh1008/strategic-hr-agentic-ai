"""Synthetic resource-server admission lab; not an OAuth implementation."""
from dataclasses import dataclass, asdict
from datetime import date
import hashlib,json,sqlite3
from cryptography.exceptions import InvalidSignature


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


class Denied(ValueError):
    pass


@dataclass(frozen=True)
class Grant:
    issuer: str
    audience: str
    actor: str
    subject: str
    tenant: str
    purpose: str
    scope: str
    epoch: int
    expires: int


@dataclass(frozen=True)
class Employee:
    tenant: str
    employee: str
    jurisdiction: str
    policy_group: str
    observed: int
    active: bool


@dataclass(frozen=True)
class Policy:
    key: str
    jurisdiction: str
    group: str
    effective: date
    until: date
    recorded: date
    priority: int
    text: str
    reviewed: bool = True


@dataclass(frozen=True)
class Request:
    employee: str
    tool: str
    version: int
    purpose: str
    event: date
    knowledge: date


@dataclass(frozen=True)
class Directory:
    tenant: str
    employee: str
    active: bool
    epoch: int
    observed: int


def admit(grant, signature, issuer_key, directory, employee, request, policies, now, today):
    """All inputs except request come from trusted adapters in this synthetic lab."""
    try:
        issuer_key.verify(signature, canonical(asdict(grant)))
    except InvalidSignature as e:
        raise Denied('signature') from e
    if (grant.issuer,grant.audience,grant.actor,grant.scope) != ('lab-sts','hr-policy','hr-reader','policy:read'):
        raise Denied('resource boundary')
    if grant.expires <= now or grant.expires > now+300:
        raise Denied('token lifetime')
    if not directory.active or not employee.active or directory.epoch != grant.epoch:
        raise Denied('revoked or inactive')
    if not all(0 <= now-t <= 60 for t in (directory.observed,employee.observed)):
        raise Denied('stale or future attributes')
    if not (grant.tenant == directory.tenant == employee.tenant and grant.subject == directory.employee == employee.employee == request.employee):
        raise Denied('tenant or subject mismatch')
    if (request.tool,request.version,request.purpose,grant.purpose) != ('policy.lookup',1,'employee-self-service','employee-self-service'):
        raise Denied('contract or purpose')
    if request.knowledge > today or request.event > today:
        raise Denied('future query')
    candidates=[p for p in policies if p.reviewed and p.jurisdiction==employee.jurisdiction and p.group in ('*',employee.policy_group) and p.effective<=request.event<p.until and p.recorded<=request.knowledge]
    if not candidates:
        raise Denied('no applicable policy')
    top=max(p.priority for p in candidates)
    winners=[p for p in candidates if p.priority==top]
    if len(winners)!=1:
        raise Denied('ambiguous policy')
    p=winners[0]
    # Do not pass employee identity, raw tokens or HRIS records to the model.
    content={'policy':p.key,'excerpt':p.text,'jurisdiction':p.jurisdiction,'event':str(request.event),'knowledge':str(request.knowledge)}
    # Receipt stays in the trusted layer, not the prompt.
    proof=digest({'grant':asdict(grant),'request':{**asdict(request),'event':str(request.event),'knowledge':str(request.knowledge)},'content':content,'directory_observed':directory.observed,'employee_observed':employee.observed})
    return content,proof


class ReadWorkflow:
    """Checkpoint only opaque fingerprints; never persist a model prompt or credentials."""
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS work (id TEXT PRIMARY KEY, intent TEXT NOT NULL, state TEXT NOT NULL, proof TEXT, result TEXT)')
        self.db.commit()
    def start(self,id,intent):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO work VALUES (?, ?, ?, NULL, NULL)',(id,intent,'pending'))
            row=self.db.execute('SELECT intent FROM work WHERE id=?',(id,)).fetchone()
            if row[0]!=intent: raise Denied('request collision')
    def checkpoint(self,id,intent,proof):
        with self.db:
            changed=self.db.execute("UPDATE work SET state='admitted',proof=? WHERE id=? AND intent=? AND state IN ('pending','admitted')",(proof,id,intent)).rowcount
            if changed!=1: raise Denied('invalid transition')
    def finish(self,id,intent,proof,recheck,result_digest):
        # Recompute the admission from current trusted attributes. Failure must not release output.
        if recheck()!=proof: raise Denied('admission changed')
        with self.db:
            changed=self.db.execute("UPDATE work SET state='done',result=? WHERE id=? AND intent=? AND proof=? AND state='admitted'",(result_digest,id,intent,proof)).rowcount
            if changed!=1: raise Denied('invalid transition')
    def state(self,id):
        return self.db.execute('SELECT state FROM work WHERE id=?',(id,)).fetchone()[0]
    def close(self): self.db.close()
