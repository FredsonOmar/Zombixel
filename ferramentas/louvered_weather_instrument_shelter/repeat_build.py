"""Two fresh offline Mixar builds; same immutable builder/claim/dependencies."""
from pathlib import Path
import hashlib,json,subprocess,sys
from geometry_complete import guard,safe_file,recipe_hashes
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/louvered-weather-instrument-shelter';EXE=Path('C:/Program Files/Mixar/mixar.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    guard();deps=[ROOT/'ferramentas/louvered_weather_instrument_shelter'/n for n in ('build.py','exported_checks.py','geometry_complete.py','repeat_build.py','render.py','run_auditors.py','final_verify.py','ownhelpers.py','ownership.json')]+[ROOT/p for p in ('ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py')]+[EXE]
    original=sha(OUT/'history-before-completion/shelter_a.glb')
    def snap():
        sources={str(p):sha(p) for p in deps};sources.update(recipe_hashes());assert len(sources)>6;return sources
    snapshots=[snap()];runs=[];hashes=[];passed=False;error=None
    try:
        for name in ('shelter_a.glb','shelter_b.glb'):
            guard();target=safe_file(name);log=safe_file('verified-'+name+'.log')
            cmd=[str(EXE),'-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(deps[0]),'--',name]
            p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            raw,_=p.communicate(timeout=180);guard();log.write_bytes(raw);assert raw and p.returncode==0
            hashes.append(sha(target));snapshots.append(snap())
            runs.append(dict(command=cmd,pid=p.pid,returncode=p.returncode,output=target.name,output_sha256=hashes[-1],output_bytes=target.stat().st_size,log=log.name,log_sha256=sha(log),log_bytes=log.stat().st_size))
            assert snapshots[0]==snapshots[-1],'Inputs changed during builds'
        assert len(runs)==2 and len({r['pid'] for r in runs})==2
        assert hashes[0]==hashes[1]==original,'Builds differ from each other or preserved valid candidate'
        passed=True
    except Exception as e:error=repr(e)
    receipt=dict(passed=passed,sha256=hashes[0] if hashes else None,output_sha256=hashes,snapshots=snapshots,runs=runs,error=error,limitations='Fresh independent processes, same environment. Exporter bundled with hashed executable; OS/runtime libraries not independently inventoried.')
    safe_file('determinism.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    print(json.dumps(dict(passed=passed,sha256=receipt['sha256'],exit_codes=[r['returncode'] for r in runs],error=error)))
    return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
