import hashlib,json,subprocess
from pathlib import Path
r=Path(r'C:/Projects/jogo godot 2'); t=r/'ferramentas/industrial_cyclone_separator'; o=r/'output/industrial-cyclone-separator/raw-build-v2'; exe=Path(r'C:/Program Files/Mixar/mixar.exe'); exporter=Path(r'C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
deps=[t/'build.py',t/'run_pair.py',t/'specification-v2.json',t/'ownership.json',exe]+sorted(exporter.rglob('*.py'))
def snap(): return {str(p):h(p) for p in deps}
if not exporter.is_dir(): raise RuntimeError('exporter sources missing')
if o.exists(): raise RuntimeError('raw directory already exists')
o.mkdir(parents=True,exist_ok=False); snapshots=[snap()]; runs=[]
for name in ['cyclone_a.glb','cyclone_b.glb']:
 cmd=[str(exe),'-b','--factory-startup','--python-exit-code','5','--python',str(t/'build.py'),'--',str(o/name)]
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT); log=o/(name+'.log'); log.write_bytes(p.stdout); runs.append({'command':cmd,'exit_code':p.returncode,'log':str(log),'log_sha256':h(log)}); snapshots.append(snap())
 if p.returncode: raise RuntimeError('build failed; log: '+str(log))
model_hashes=[h(o/name) for name in ['cyclone_a.glb','cyclone_b.glb']]
receipt={'snapshots':snapshots,'runs':runs,'model_sha256':model_hashes,'identical':model_hashes[0]==model_hashes[1],'dependencies_unchanged':snapshots[0]==snapshots[1]==snapshots[2]}
with (o/'pair-receipt.json').open('x',encoding='utf8') as f: json.dump(receipt,f,indent=2)
print(json.dumps({k:v for k,v in receipt.items() if k!='snapshots'},indent=2))
if not receipt['identical'] or not receipt['dependencies_unchanged']: raise RuntimeError('repeatability failed')
