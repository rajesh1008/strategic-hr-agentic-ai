import json,tempfile
from pathlib import Path
from release_lab import *

def run():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td); a,b,c=p/'v1',p/'v2',p/'v3';h1=build(a,1);h2=build(b,2);h3=build(c,3)
        s=Rollout(p/'live.db');s.initialise(a,h1);s.start(b,h2,1)
        stages=[s.advance(b,h2,s.state()[0],authored(prefix=f"stage{i}-")) for i in range(3)]
        s.start(c,h3,s.state()[0]);failed=s.advance(c,h3,s.state()[0],authored(bad='unsafe',prefix='candidate3-'))
        assert s.state()[1]==h2
        s.record('r1','digest1');s.record('r2','digest2');bak=p/'backup.db';pin=s.backup(bak);gen=s.state()[0]
        clean=restore(bak,pin,p/'clean.db',s.evidence(),gen)
        s.record('r3','digest3');stale=restore(bak,pin,p/'stale.db',s.evidence(),gen)
        s.close()
        return {'stages':stages,'unsafe_candidate':failed,'stable_version':2,'clean_restore':clean,'stale_restore':stale,'production_gate':production_gate()}
if __name__=='__main__': print(json.dumps(run(),indent=2))
