"""Run two real fresh-process full support rebuilds and compare hashes.
No renders or gameplay changes. Preserve the previous delivery as diagnostic evidence.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
TOOL=Path(__file__).resolve().parent
OUT=ROOT/'output/structure-completion-batch/support'
ASSETS=ROOT/'assets/environment_3d/structure_completion_batch/support'
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    spec=json.loads((TOOL.parent/'manifest.json').read_text(encoding='utf-8'))
    paths={row['id']+'_'+state:ASSETS/(row['id']+'_'+state+'.glb') for row in spec['items'] if row['group']=='support' for state in row['states']}
    snapshot=OUT/'before-final-rebuild'
    snapshot.mkdir(exist_ok=True)
    for name,path in paths.items():
        target=snapshot/path.name
        if path.is_file() and not target.exists():
            shutil.copy2(path,target)
            assert sha(path)==sha(target)
    rounds=[]
    env=dict(os.environ,SUPPORT_SKIP_RENDER='1')
    for index in (1,2):
        logs=[]
        for filename in ('stretcher_bin.py','cabinets.py','bench_container.py'):
            log=OUT/('repeat-'+str(index)+'-'+filename+'.log')
            with log.open('w',encoding='utf-8') as stream:
                child=subprocess.run([str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(TOOL/filename)],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=180)
            logs.append({'path':str(log),'exit_code':child.returncode})
            if child.returncode:
                raise RuntimeError('Authoring failed; see '+str(log))
        hashes={name:sha(path) for name,path in paths.items()}
        rounds.append({'index':index,'hashes':hashes,'logs':logs})
        (OUT/'repeat-progress.json').write_text(json.dumps(rounds,indent=2),encoding='utf-8')
    failures=[name for name in paths if rounds[0]['hashes'][name]!=rounds[1]['hashes'][name]]
    result={'passed':not failures,'artifacts':len(paths),'rounds':rounds,'mismatches':failures,'scope':'fresh-process deterministic authored geometry only; not Godot or aesthetics'}
    (OUT/'determinism.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'passed':not failures,'artifacts':len(paths),'mismatches':failures}))
    return bool(failures)


if __name__=='__main__':
    sys.exit(main())
