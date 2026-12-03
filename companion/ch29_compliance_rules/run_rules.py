from payroll_rules import *
W=date(2026,11,30); K=CHECK
out={'label':'synthetic restricted teaching fixture','us':weekly_pay(D(46),D(20),D(92),D(46),floor=D(15),work_date=W,known_date=K,attested=True),'india':india_daily(D(10),D(8),D(150),floor=D(120),work_date=W,known_date=K,attested=True),'pt_feb':karnataka_pt(date(2026,2,1),K,liable=True,attested=True),'pt_nov':karnataka_pt(W,K,liable=True,attested=True),'retro':correction('synthetic-01',D(1000),D(1127),'old','new')}
print(json.dumps(out,default=str,indent=2))
