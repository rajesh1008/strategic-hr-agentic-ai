from hris_contract import *
from tempfile import TemporaryDirectory
from pathlib import Path

def run():
    with TemporaryDirectory() as d:
        m=Mirror(Path(d)/'db','T1','workday');g=ReadGrant('T1','E1','employee-self-service',7,120);r=mock_row('workday')
        m.apply('page1','initial','next',[r]);out={}
        try:m.context(g,'E1','2026-12-02',100,7)
        except Reject as e:out['partial']=str(e)
        try:m.apply('page2','next','delta',[],True,True)
        except RuntimeError:out['cursor_after_failure']=m.status()[0]
        m.apply('page2','next','delta',[],True);out['replay']=m.apply('page2','next','delta',[],True);out['context']=m.context(g,'E1','2026-12-02',100,7);out['proposal']=proposal(out['context'],{'type':'review-policy-group','reason_code':'employee-dispute'});out['status']=m.status();m.close();return out
if __name__=='__main__': print(json.dumps(run(),indent=2))
