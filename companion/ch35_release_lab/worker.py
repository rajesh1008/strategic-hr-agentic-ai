"""Synthetic read-only process; no HRIS, model, network or credentials."""
import json, sys
from pathlib import Path
c=json.loads(Path(sys.argv[1]).read_text())
if c['environment']!='isolated-lab' or c['schema']!=1 or not c['read_only']:
    raise SystemExit(2)
if not c['ready']:
    raise SystemExit(3)
print(json.dumps({'version':c['version'],'ready':True,'schema':c['schema'],'operation':'synthetic-read'}))
