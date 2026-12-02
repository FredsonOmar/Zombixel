"""Run read-only resource and reimported normal auditors on the exact candidate."""
from pathlib import Path
import json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from geometry_complete import guard,safe_file,sha,ROOT,OUT
EXE=Path('C:/Program Files/Mixar/mixar.exe')
def main():
    guard();model=safe_file('climb_a.glb');h=sha(model)
    resource=ROOT/'ferramentas/forest_lookout_tower/validate.py'
    normal=ROOT/'ferramentas/timber_mine_entrance/normal_audit.py'
    sources=[ROOT/'ferramentas/outdoor_bouldering_wall'/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownership.json')]
    tasks=[('resources',[sys.executable,'-B',str(resource),str(model)]+sum((['--source',str(s)] for s in sources),[])),
           ('normals',[str(EXE),'-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(normal),'--',str(model),str(safe_file('normal-report.json'))])]
    deps=[resource,normal,ROOT/'ferramentas/structure_completion_batch/tangent_check.py',Path(__file__),*sources]
    before={str(p.relative_to(ROOT)):sha(p) for p in deps}
    def run(task):
        name,cmd=task;p=subprocess.run(cmd,capture_output=True,timeout=180)
        guard();log=safe_file(name+'-verified.log');log.write_bytes(p.stdout+p.stderr)
        assert p.returncode==0,(name,p.returncode,(p.stdout+p.stderr).decode(errors='replace'))
        if name=='resources':
            report=json.loads(p.stdout);assert report['status']=='pass' and report['sha256']==h
            safe_file('resource-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        else:
            report=json.loads(safe_file('normal-report.json').read_text(encoding='utf8'));assert report['pass'] and report['sha256']==h
        return dict(name=name,command=cmd,returncode=p.returncode,log=log.name,log_sha256=sha(log),log_bytes=log.stat().st_size)
    with ThreadPoolExecutor(max_workers=2) as pool:runs=list(pool.map(run,tasks))
    after={str(p.relative_to(ROOT)):sha(p) for p in deps};assert before==after and sha(model)==h
    report=dict(passed=True,sha256=h,runs=runs,dependency_hashes_before=before,dependency_hashes_after=after)
    safe_file('auditor-receipt.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(dict(passed=True,sha256=h,exit_codes=[r['returncode'] for r in runs])))
if __name__=='__main__':main()
