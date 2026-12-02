"""Freeze dependencies, execute two builds and all three auditors in fresh staging."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-maintenance-platform'
DEPS=[HERE/n for n in ['build.py','audit_specific.py','audit_interfaces.py','audit_nominal.py','render_staging.py','ownership.json','finalize.py']]+[ROOT/p for p in ['ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py','ferramentas/workshop_interior/test_assets.py','ferramentas/industrial_cylinder_storage_cage/geometry.py']]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snap():return {p.relative_to(ROOT).as_posix():sha(p) for p in DEPS}
def main():
 folder=OUT/'rebuilds/final-parent-01';folder.mkdir(parents=True,exist_ok=False);receipt={'snapshots':{'before':snap()},'runs':[],'models':[]}
 for i in (1,2):
  model=folder/str(i)/'plataforma.glb'
  commands=[('build',[sys.executable,str(HERE/'build.py'),str(model)])]
  commands +=[(name,[sys.executable,str(HERE/(script+'.py')),str(model),str(folder/str(i)/(name+'.json'))]) for name,script in [('resources','audit_specific'),('interfaces','audit_interfaces'),('nominal','audit_nominal')]]
  for name,argv in commands:
   run=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True);log=folder/(str(i)+'-'+name+'.log');log.write_text(run.stdout+run.stderr,encoding='utf-8');receipt['runs'].append({'command':argv,'exit_code':run.returncode,'log':log.relative_to(ROOT).as_posix(),'log_sha256':sha(log)})
   if run.returncode:raise RuntimeError('Failure: '+str(log))
  receipt['models'].append({'path':model.relative_to(ROOT).as_posix(),'sha256':sha(model)})
  receipt['snapshots']['between' if i==1 else 'after']=snap()
 receipt['passed']=receipt['snapshots']['before']==receipt['snapshots']['between']==receipt['snapshots']['after'] and len({m['sha256'] for m in receipt['models']})==1
 (folder/'receipt.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n',encoding='utf-8')
 if not receipt['passed']:raise RuntimeError('Source drift or nondeterministic models')
 print(json.dumps({'passed':True,'models':receipt['models'],'successful_commands':len(receipt['runs'])}))
if __name__=='__main__':main()
