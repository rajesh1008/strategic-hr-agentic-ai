"""Offline synthetic remittance receipt store. No external payment or filing transport."""
from dataclasses import dataclass,asdict
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
import json,sqlite3
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization

class Review(ValueError): pass

def canonical(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(o): return sha256(canonical(o)).hexdigest()
# Annexure 4, monthly base rates transcribed from KEA-hosted Kannada notification text.
# Not verified against official gazette/current orders; NEVER an admitted statutory rule.
BASE={1:('23376.43','25714.07','28285.47','31114.02'),2:('21251.30','23376.43','25714.07','28285.47'),3:('19319.36','21251.30','23376.43','25714.07')}
SKILLS=('unskilled','semi-skilled','skilled','highly-skilled')
def wage_review(zone,skill,work,known,*,annexure,normal_full_month_attested,comparable_pay):
    if type(zone) is not int or zone not in BASE or skill not in SKILLS or annexure not in (1,3): raise Review('category/schedule unresolved')
    if not date(2026,5,25)<=work<=known==date(2026,12,2): raise Review('outside review window')
    if normal_full_month_attested is not True: raise Review('normal hours/partial period unresolved')
    if not isinstance(comparable_pay,D) or not comparable_pay.is_finite() or comparable_pay<0: raise Review('invalid comparable pay')
    base=D(BASE[zone][SKILLS.index(skill)])
    return {'status':'review_only_not_admitted','base_candidate':str(base),'base_gap_candidate':str(max(D(0),base-comparable_pay)),'vda':'unverified','rule':'KA-2026-05-22-annex4-candidate'}

def rows_index(rows,period,scheme):
    out={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!= {'employee','period','scheme','rule_version','paise'}: raise Review('row schema')
        if not isinstance(row['employee'],str) or not row['employee'].startswith('synthetic-') or row['period']!=period or row['scheme']!=scheme or not isinstance(row['rule_version'],str) or not row['rule_version'] or type(row['paise']) is not int or row['paise']<0: raise Review('row scope/value')
        k=row['employee']
        if k in out: raise Review('duplicate employee')
        out[k]=row.copy()
    if not out: raise Review('empty batch')
    return [out[k] for k in sorted(out)]

def proposal(batch_id,period,scheme,expected,readback,expiry):
    if not isinstance(batch_id,str) or not batch_id.startswith('synthetic-') or period!='2026-11' or scheme!='PF-DEMO' or type(expiry) is not int: raise Review('sandbox scope')
    a,b=rows_index(expected,period,scheme),rows_index(readback,period,scheme)
    if a!=b: raise Review('allocation mismatch')
    return {'purpose':'offline-receipt-only','batch_id':batch_id,'period':period,'scheme':scheme,'rows':a,'total_paise':sum(r['paise'] for r in a),'reconciliation_digest':digest({'expected':a,'readback':b}),'expiry':expiry}

def validate(p):
    if set(p)!={'purpose','batch_id','period','scheme','rows','total_paise','reconciliation_digest','expiry'}: raise Review('proposal fields')
    rebuilt=proposal(p['batch_id'],p['period'],p['scheme'],p['rows'],p['rows'],p['expiry'])
    if canonical(p)!=canonical(rebuilt): raise Review('proposal binding')

def sign(private,p,role):
    validate(p)
    return private.sign(canonical({'role':role,'proposal':p}))

class ReceiptStore:
    def __init__(self,path,review_key,finance_key):
        if review_key.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)==finance_key.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw): raise Review('distinct approval keys required')
        self.db=sqlite3.connect(path); self.keys={'reviewer':review_key,'finance':finance_key}; self.revoked=set()
        self.db.execute('CREATE TABLE IF NOT EXISTS receipts (batch_id TEXT PRIMARY KEY, digest TEXT NOT NULL, receipt TEXT NOT NULL)');self.db.commit()
    def lookup(self,batch_id):
        row=self.db.execute('SELECT receipt FROM receipts WHERE batch_id=?',(batch_id,)).fetchone();return json.loads(row[0]) if row else None
    def submit(self,p,sigs,now,*,identity,fault=None):
        if identity!='synthetic-dispatcher': raise Review('dispatcher required')
        validate(p)
        if type(now) is not int or now>=p['expiry']: raise Review('expired')
        if set(sigs)!=set(self.keys): raise Review('dual approval required')
        for role,key in self.keys.items():
            if role in self.revoked: raise Review('revoked approval')
            try: key.verify(sigs[role],canonical({'role':role,'proposal':p}))
            except InvalidSignature as e: raise Review('invalid signature') from e
        h=digest(p)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.lookup(p['batch_id'])
            if old:
                if old['proposal_digest']!=h: raise Review('batch collision')
                return old
            if fault=='before_commit': raise RuntimeError('injected precommit failure')
            rec={'status':'synthetic_receipt_only','batch_id':p['batch_id'],'proposal_digest':h,'total_paise':p['total_paise'],'rows_digest':digest(p['rows'])}
            self.db.execute('INSERT INTO receipts VALUES(?,?,?)',(p['batch_id'],h,canonical(rec).decode()))
        if fault=='after_commit': raise RuntimeError('injected lost response')
        return rec

def confirmed(p,receipt):
    return receipt=={'status':'synthetic_receipt_only','batch_id':p['batch_id'],'proposal_digest':digest(p),'total_paise':p['total_paise'],'rows_digest':digest(p['rows'])}
