import hashlib,json,subprocess
from pathlib import Path
r=Path(r'C:\Projects\jogo godot 2'); t=r/'ferramentas/dry_circular_settling_basin'; o=r/'output/dry-circular-settling-basin/raw-build'; exe=Path(r'C:\Program Files\Mixar\mixar.exe')
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
deps=[t/'build.py',t/'ownership.json',exe]
def snap(): return {str(p):h(p) for p in deps}
if o.exists() and any(o.iterdir()): raise RuntimeError('raw destination not empty')
o.mkdir(parents=True,exist_ok=True); snapshots=[snap()]; runs=[]
for name in ['basin_a.glb','basin_b.glb']:
 cmd=[str(exe),'-b','--factory-startup','--python-exit-code','5','--python',str(t/'build.py'),'--',str(o/name)]
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT); (o/(name+'.log')).write_bytes(p.stdout); runs.append({'command':cmd,'exit_code':p.returncode,'log':str(o/(name+'.log'))}); snapshots.append(snap())
 if p.returncode: raise RuntimeError('build failed, see '+str(o/(name+'.log')))
model_hashes=[h(o/name) for name in ['basin_a.glb','basin_b.glb']]
receipt={'snapshots':snapshots,'runs':runs,'model_sha256':model_hashes,'identical':model_hashes[0]==model_hashes[1],'dependencies_unchanged':snapshots[0]==snapshots[1]==snapshots[2]}
(o/'pair-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf8'); print(json.dumps(receipt,indent=2))
if not receipt['identical'] or not receipt['dependencies_unchanged']: raise RuntimeError('repeatability failed')
