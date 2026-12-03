"""CI entrypoint for a trusted runner; no release credential or publishing action."""
import subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
subprocess.run([sys.executable,'-m','pytest','-q',str(root/'companion')],cwd=root,check=True)
subprocess.run([sys.executable,str(Path(__file__).with_name('run_lab.py'))],cwd=root,check=True)
# Test success never overrides the known failed production gates.
from release_lab import production_gate
assert not production_gate()['production_allowed']
