import hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'output/urban-underpass-stair-entrance/raw-build';T=R/'ferramentas/urban_underpass_stair_entrance';exe=Path('C:/Program Files/Mixar/mixar.exe')
inputs=[T/'build.py',T/'ownership.json',exe]
def hashes():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
if O.exists() or O.is_symlink():raise FileExistsError(O)
before=hashes();runs=[]
for n in ('stair_a.glb','stair_b.glb'):
 cmd=[str(exe),'-b','--factory-startup','--python-exit-code','5','--python',str(T/'build.py'),'--',n]
 p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',errors='replace');O.mkdir(parents=True,exist_ok=True);(O/(n+'.log')).write_text(p.stdout+'\n---stderr---\n'+p.stderr,encoding='utf8');runs.append({'command':cmd,'exit_code':p.returncode,'log':n+'.log','model_sha256':hashlib.sha256((O/n).read_bytes()).hexdigest() if (O/n).exists() else None})
 if p.returncode:raise RuntimeError(runs[-1])
 if n=='stair_a.glb':middle=hashes()
after=hashes();r={'snapshots':{'before':before,'between':middle,'after':after},'runs':runs,'input_unchanged':before==middle==after,'models_identical':runs[0]['model_sha256']==runs[1]['model_sha256']};(O/'repeatability.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2));assert r['input_unchanged'] and r['models_identical']
