"""Repeat two fresh local builds and audits, recording before/between/after inputs."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-louvered-screen'
DEPS=[HERE/n for n in ['build.py','ownership.json','contract.json','make_contract.py','audit.py','complete_audit.py','render.py','repeat.py']]+[ROOT/p for p in ['ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py','ferramentas/industrial_cantilever_rack/audit.py','ferramentas/industrial_cylinder_storage_cage/geometry.py','ferramentas/workshop_interior/test_assets.py']]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot():return {p.relative_to(ROOT).as_posix():sha(p) for p in DEPS}
def main():
 folder=OUT/'rebuilds/final-parent';folder.mkdir(parents=True,exist_ok=False);receipt={'snapshots':[snapshot()],'runs':[],'models':[]}
 for i in (1,2):
  target=folder/str(i);report=target/'audit.json';model=target/'painel_venezianas.glb'
  for name,argv in [('build',[sys.executable,str(HERE/'build.py'),str(target)]),('audit',[sys.executable,str(HERE/'complete_audit.py'),str(model),str(report)])]:
   run=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True);log=folder/(str(i)+'-'+name+'.log');log.write_text(run.stdout+run.stderr,encoding='utf-8');receipt['runs'].append({'command':argv,'exit_code':run.returncode,'log':log.relative_to(ROOT).as_posix(),'sha256':sha(log)})
   if run.returncode:raise RuntimeError('Failed: '+str(log))
  receipt['models'].append({'path':model.relative_to(ROOT).as_posix(),'sha256':sha(model)});receipt['snapshots'].append(snapshot())
 receipt['passed']=receipt['snapshots'][0]==receipt['snapshots'][1]==receipt['snapshots'][2] and len({m['sha256'] for m in receipt['models']})==1
 with (folder/'receipt.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2,allow_nan=False)
 if not receipt['passed']:raise RuntimeError('Model/recipe drift')
 print(json.dumps({'passed':True,'models':receipt['models'],'subprocesses':len(receipt['runs'])}))
if __name__=='__main__':main()
