import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; TOOLS=Path(__file__).resolve().parent
OUT=ROOT/'output/neighborhood-stepped-cinema/raw-build'; EXE=Path('C:/Program Files/Mixar/mixar.exe')
ADDON=Path('C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot():
 files=[TOOLS/'build.py',TOOLS/'run_pair.py',TOOLS/'specification.json',TOOLS/'ownership.json',EXE]+sorted(ADDON.rglob('*.py'))
 if len(files)<6: raise RuntimeError('Exporter not found')
 return {str(p):digest(p) for p in files}
def main():
 if OUT.exists(): raise FileExistsError('Fresh raw-build required')
 if not EXE.is_file() or not ADDON.is_dir(): raise FileNotFoundError('Mixar or exporter missing')
 claim=json.loads((TOOLS/'ownership.json').read_text(encoding='utf8'))
 if (claim['id'],claim['owner'])!=('neighborhood_stepped_cinema','fountain-follow-on-stepped-cinema'): raise RuntimeError('Ownership mismatch')
 snaps=[snapshot()]; OUT.mkdir(parents=True,exist_ok=False); runs=[]
 for n in ('a','b'):
  model=OUT/('cinema_'+n+'.glb'); log=OUT/('cinema_'+n+'.log')
  cmd=[str(EXE),'-b','--factory-startup','--python-exit-code','5','--python',str(TOOLS/'build.py'),'--',str(model)]
  result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  log.write_bytes(result.stdout)
  runs.append({'command':cmd,'exit_code':result.returncode,'log':str(log),'log_sha256':digest(log),'model':str(model),'model_sha256':digest(model) if model.is_file() else None})
  snaps.append(snapshot())
  if result.returncode or not model.is_file(): raise RuntimeError('Build failed; see '+str(log))
 receipt={'snapshots':snaps,'runs':runs,'model_sha256':[r['model_sha256'] for r in runs],'identical':runs[0]['model_sha256']==runs[1]['model_sha256'],'dependencies_unchanged':snaps[0]==snaps[1]==snaps[2],'external_sources':[]}
 (OUT/'pair-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
 print(json.dumps({k:receipt[k] for k in ('model_sha256','identical','dependencies_unchanged')}))
 if not receipt['identical'] or not receipt['dependencies_unchanged']: raise RuntimeError('Reproducibility failed')
if __name__=='__main__': main()
