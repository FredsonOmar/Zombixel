import hashlib,json,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]; O=R/'output/coastal-octagonal-lighthouse/raw-build'; T=R/'ferramentas/coastal_octagonal_lighthouse'; exe=Path('C:/Program Files/Mixar/mixar.exe')
inputs=[T/'build.py',T/'ownership.json',exe]
def hashes():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
assert not O.exists() and not O.is_symlink(); before=hashes(); runs=[]
for n in ('lighthouse_a.glb','lighthouse_b.glb'):
 cmd=[str(exe),'-b','--factory-startup','--python-exit-code','5','--python',str(T/'build.py'),'--',n]
 p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',errors='replace'); O.mkdir(parents=True,exist_ok=True); (O/(n+'.log')).write_text(p.stdout+'\n---stderr---\n'+p.stderr,encoding='utf8'); runs.append({'command':cmd,'exit_code':p.returncode,'log':n+'.log','model_sha256':hashlib.sha256((O/n).read_bytes()).hexdigest() if (O/n).exists() else None}); assert p.returncode==0
 if n=='lighthouse_a.glb': middle=hashes()
after=hashes(); report={'snapshots':{'before':before,'between':middle,'after':after},'runs':runs,'input_unchanged':before==middle==after,'models_identical':runs[0]['model_sha256']==runs[1]['model_sha256']}; (O/'repeatability.json').write_text(json.dumps(report,indent=2),encoding='utf8'); print(json.dumps(report,indent=2)); assert report['input_unchanged'] and report['models_identical']
