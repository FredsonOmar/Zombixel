import hashlib, json, subprocess
from pathlib import Path
r=Path('C:/Projects/jogo godot 2'); t=r/'ferramentas/park_open_air_amphitheater'; o=r/'output/park-open-air-amphitheater/raw-build'; exe=Path('C:/Program Files/Mixar/mixar.exe'); exporter=Path('C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
if not exporter.is_dir(): raise RuntimeError('exporter sources missing')
def snap():
    deps=[t/'build.py',t/'run_pair.py',t/'specification.json',t/'ownership.json',exe]+sorted(exporter.rglob('*.py'))
    return {str(p):h(p) for p in deps}
if o.exists(): raise RuntimeError('raw directory already exists')
claim=json.loads((t/'ownership.json').read_text(encoding='utf8'))
if claim['id']!='park_open_air_amphitheater' or claim['owner']!='fountain-follow-on-open-air-amphitheater': raise RuntimeError('claim mismatch')
snapshots=[snap()]; o.mkdir(parents=True,exist_ok=False); runs=[]
for name in ['amphitheater_a.glb','amphitheater_b.glb']:
    cmd=[str(exe),'-b','--factory-startup','--python-exit-code','5','--python',str(t/'build.py'),'--',str(o/name)]
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT); log=o/(name+'.log'); log.write_bytes(p.stdout); runs.append({'command':cmd,'exit_code':p.returncode,'log':str(log),'log_sha256':h(log)}); snapshots.append(snap())
    if p.returncode: raise RuntimeError('build failed; log: '+str(log))
model_hashes=[h(o/name) for name in ['amphitheater_a.glb','amphitheater_b.glb']]
receipt={'snapshots':snapshots,'runs':runs,'model_sha256':model_hashes,'identical':model_hashes[0]==model_hashes[1],'dependencies_unchanged':snapshots[0]==snapshots[1]==snapshots[2], 'external_sources':[]}
with (o/'pair-receipt.json').open('x',encoding='utf8') as f: json.dump(receipt,f,indent=2)
print(json.dumps({k:v for k,v in receipt.items() if k!='snapshots'},indent=2))
if not receipt['identical'] or not receipt['dependencies_unchanged']: raise RuntimeError('repeatability failed')
