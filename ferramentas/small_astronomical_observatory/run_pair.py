import hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]; T=R/'ferramentas/small_astronomical_observatory'; O=R/'output/small-astronomical-observatory/raw-build'; exe=Path('C:/Program Files/Mixar/mixar.exe')
inputs=[T/'build.py',T/'ownership.json',exe]
def hashes(): return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
if O.exists() or O.is_symlink(): raise FileExistsError(O)
before=hashes(); runs=[]
for n in ('observatory_a.glb','observatory_b.glb'):
 cmd=[str(exe),'-b','--factory-startup','--python-exit-code','5','--python',str(T/'build.py'),'--',n]
 p=subprocess.run(cmd,capture_output=True); O.mkdir(parents=True,exist_ok=True)
 with (O/(n+'.stdout.log')).open('xb') as f: f.write(p.stdout)
 with (O/(n+'.stderr.log')).open('xb') as f: f.write(p.stderr)
 runs.append({'command':cmd,'exit_code':p.returncode,'stdout':n+'.stdout.log','stderr':n+'.stderr.log','model_sha256':hashlib.sha256((O/n).read_bytes()).hexdigest() if (O/n).exists() else None})
 if p.returncode: raise RuntimeError('build failed; logs preserved')
 if n=='observatory_a.glb': middle=hashes()
after=hashes(); report={'snapshots':{'before':before,'between':middle,'after':after},'runs':runs,'input_unchanged':before==middle==after,'models_identical':runs[0]['model_sha256']==runs[1]['model_sha256']}
with (O/'repeatability.json').open('x',encoding='utf8') as f: json.dump(report,f,indent=2)
print(json.dumps(report,indent=2))
if not report['input_unchanged'] or not report['models_identical']: raise RuntimeError('repeatability failed')
