"""Fresh review28 rebuild, preserving all candidates and canonical/baseline files."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-28'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    dest=OUT/'determinism-rebuild-low-transom28'
    target=OUT/'determinism-low-transom28.json'
    if target.exists():raise RuntimeError('Immutable corrected rebuild receipt exists')
    if dest.exists():raise RuntimeError('Fresh rebuild target exists')
    inputs=list(Path(__file__).parent.glob('*.py'))
    inputs.extend(ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py'))
    inputs.append(ROOT/'ferramentas/build_ak47_classic.py')
    recipe={p.relative_to(ROOT).as_posix():sha(p) for p in inputs}
    snapshot=json.loads((OUT/'baseline-review27/snapshot.json').read_text())
    protected=json.loads((OUT.parent/'protected-before.json').read_text())
    original={str(ROOT/p):sha(ROOT/p) for p in snapshot}
    original.update({p:sha(p) for p in protected})
    models=sorted((OUT/'candidate').glob('*.glb'));assert len(models)==2
    expected={p.name:sha(p) for p in models}
    env=os.environ.copy();env['HOUSING28_OUT']=str(dest);env['PYTHONDONTWRITEBYTECODE']='1'
    proc=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('build.py'))],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
    (OUT/'determinism-rebuild-low-transom28.log').write_text('exit_code: '+str(proc.returncode)+'\n'+proc.stdout+'\n'+proc.stderr,encoding='utf-8')
    assert proc.returncode==0
    for p in models:assert sha(p)==sha(dest/p.name)==expected[p.name]
    for p,value in original.items():assert sha(p)==value,p
    for p,value in recipe.items():assert sha(ROOT/p)==value,p
    for row in snapshot.values():assert sha(row['snapshot'])==row['sha256']
    assert all(sha(p)==value for p,value in protected.items())
    report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exit_code':0,'fresh_process':True,'identical':True,'models':[{'candidate':str(p),'rebuilt':str(dest/p.name),'sha256':expected[p.name]} for p in models],'source_hashes':recipe,'snapshot_count':len(snapshot),'protected_count':len(protected),'observed_unchanged':original,'limits':['One fresh local rebuild; not engine runtime validation or independent visual acceptance.','Pre/post hashes cannot prove absence of transient writes.']}
    target.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'identical':True,'models':report['models'],'snapshot':len(snapshot),'protected':len(protected)},indent=2))

if __name__=='__main__':main()
