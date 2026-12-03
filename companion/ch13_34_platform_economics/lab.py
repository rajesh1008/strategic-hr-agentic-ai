"""Synthetic aggregate data platform and automation economics; no external writes."""
import hashlib, json, sqlite3
from datetime import date
from decimal import Decimal as D

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def day(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s: raise ValueError('date')
    return s

def integer(n):
    if type(n) is not int or n<0: raise ValueError('nonnegative integer required')
    return n

class Platform:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS batches(tenant TEXT, batch TEXT, digest TEXT, recorded TEXT, PRIMARY KEY(tenant,batch));
        CREATE TABLE IF NOT EXISTS facts(tenant TEXT, unit TEXT, effective TEXT, recorded TEXT, count INTEGER, batch TEXT, PRIMARY KEY(tenant,unit,effective,recorded));''')
    def ingest(self,tenant,batch,recorded,rows,expected_count,expected_digest,fail=False):
        day(recorded); integer(expected_count)
        if not tenant or not batch or not isinstance(rows,list) or len(rows)!=expected_count or digest(rows)!=expected_digest: raise ValueError('manifest mismatch')
        keys=set()
        for r in rows:
            if set(r)!={'unit','effective','count'} or not isinstance(r['unit'],str) or not r['unit']: raise ValueError('closed schema')
            day(r['effective'])
            if r['count'] is not None: integer(r['count'])
            key=r['unit'],r['effective']
            if key in keys: raise ValueError('duplicate key')
            keys.add(key)
        identity=digest([recorded,rows])
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.db.execute('SELECT digest FROM batches WHERE tenant=? AND batch=?',(tenant,batch)).fetchone()
            if old:
                if old[0]!=identity: raise ValueError('batch collision')
                return 'replayed'
            for r in rows:
                self.db.execute('INSERT INTO facts VALUES (?,?,?,?,?,?)',(tenant,r['unit'],r['effective'],recorded,r['count'],batch))
            if fail: raise RuntimeError('injected before receipt')
            self.db.execute('INSERT INTO batches VALUES (?,?,?,?)',(tenant,batch,identity,recorded))
        return 'committed'
    def snapshot(self,tenant,effective,known):
        day(effective);day(known)
        rows=self.db.execute('''SELECT unit,effective,recorded,count,batch FROM facts WHERE tenant=? AND effective<=? AND recorded<=? ORDER BY unit,effective DESC,recorded DESC''',(tenant,effective,known)).fetchall()
        selected={}
        for unit,e,r,n,b in rows:
            if unit not in selected: selected[unit]=(e,r,n,b)
        active={u:v for u,v in selected.items() if v[2] is not None}
        return {'total':sum(v[2] for v in active.values()),'lineage':active,'snapshot_digest':digest([tenant,effective,known,selected])}

def scenario(volume, baseline_minutes, automated_minutes, review_minutes, exception_minutes, exceptions, realised_cash_hours, hourly_rate, operating_cost, transition_cost, worker_share):
    vals=[volume,baseline_minutes,automated_minutes,review_minutes,exception_minutes,exceptions,realised_cash_hours,hourly_rate,operating_cost,transition_cost,worker_share]
    for v in vals: integer(v)
    if exceptions>volume or worker_share>100: raise ValueError('invalid scenario')
    released=D(volume*baseline_minutes-volume*(automated_minutes+review_minutes)-exceptions*exception_minutes)/60
    if realised_cash_hours>max(released,D(0)): raise ValueError('cash conversion exceeds net capacity')
    cash=D(realised_cash_hours*hourly_rate)
    surplus=cash-operating_cost-transition_cost
    dividend=max(surplus,D(0))*D(worker_share)/100
    return {'net_hours':released,'cash_benefit':cash,'surplus':surplus,'worker_dividend':dividend,'retained_surplus':surplus-dividend,'capacity_only_hours':max(released,D(0))-realised_cash_hours}

def run():
    p=Platform(':memory:')
    def put(b,k,rows): return p.ingest('demo',b,k,rows,len(rows),digest(rows))
    put('b1','2026-10-01',[{'unit':'A','effective':'2026-09-01','count':70},{'unit':'B','effective':'2026-09-01','count':40}])
    put('b2','2026-10-15',[{'unit':'B','effective':'2026-09-01','count':45}])
    put('b3','2026-11-01',[{'unit':'B','effective':'2026-11-01','count':None}])
    base=[12000,12,3,2,15,600]
    return {'original':p.snapshot('demo','2026-09-30','2026-10-01'),'corrected':p.snapshot('demo','2026-09-30','2026-10-15'),'later':p.snapshot('demo','2026-11-30','2026-11-30'),'economics':{name:scenario(*base,h,30,6000,12000,25) for name,h in [('capacity_only',0),('partial_conversion',600),('high_conversion',1200)]}}
if __name__=='__main__': print(json.dumps(run(),indent=2,default=str))
