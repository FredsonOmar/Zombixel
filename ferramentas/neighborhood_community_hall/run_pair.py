"""Two fresh Mixar processes; preserve complete merged subprocess bytes."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'ferramentas/neighborhood_community_hall';OUT=ROOT/'output/neighborhood-community-hall/raw-build';EXE=Path('C:/Program Files/Mixar/mixar.exe')
assert not OUT.exists() and not OUT.is_symlink()
paths=[SOURCE/'build.py',SOURCE/'ownership.json',EXE]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot():return {str(p):sha(p) for p in paths}
before=snapshot();runs=[]
for name in ('hall_a.glb','hall_b.glb'):
    cmd=[str(EXE),'-b','--factory-startup','--python-exit-code','5','--python',str(SOURCE/'build.py'),'--',name]
    r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180)
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/(name+'.log')).open('xb') as f:f.write(r.stdout)
    if r.returncode!=0:raise RuntimeError('Authoring process failed: '+str(r.returncode))
    runs.append(dict(command=cmd,exit_code=r.returncode,log=name+'.log',model_sha256=sha(OUT/name)))
    if name=='hall_a.glb':between=snapshot()
after=snapshot();result=dict(snapshots=dict(before=before,between=between,after=after),runs=runs,input_unchanged=before==between==after,models_identical=runs[0]['model_sha256']==runs[1]['model_sha256'])
with (OUT/'repeatability.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
assert result['input_unchanged'] and result['models_identical']
print(json.dumps(result,indent=2))
