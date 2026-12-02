"""Reproduce tank twice in staging; never overwrite the published GLB."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/industrial-horizontal-tank'
STAGE=OUT/'staging'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def run(args,log,env=None):
    result=subprocess.run(args,cwd=ROOT,env=env,text=True,encoding='utf8',errors='replace',stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log.write_text(result.stdout,encoding='utf8')
    if result.returncode:raise RuntimeError(str(log)+': '+result.stdout[-3000:])

if __name__=='__main__':
    claim=json.loads((HERE/'ownership.json').read_text())
    assert claim['owner']=='fuel-market-continuous-urban-industrial' and claim['token']=='c60a6aab7fa4462094a1fe02563723e5'
    expected=sha(STAGE/'final-b.glb')
    rows=[]
    for suffix in ('a','b'):
        raw=STAGE/('recovery-rebuild-'+suffix+'-raw.glb')
        fixed=STAGE/('recovery-rebuild-'+suffix+'.glb')
        env=os.environ.copy();env['TANK_STAGE']=str(raw)
        run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(HERE/'build.py')],raw.with_suffix('.build.log'),env)
        run([sys.executable,'-B',str(HERE/'audit_and_fix.py'),str(raw),str(fixed)],fixed.with_suffix('.audit.log'))
        run([sys.executable,'-B',str(HERE/'test_geometry.py'),str(fixed)],fixed.with_suffix('.geometry.log'))
        assert sha(fixed)==expected,'Rebuild differs from inspected candidate; do not publish automatically'
        rows.append({'raw_sha256':sha(raw),'sha256':sha(fixed),'model':fixed.relative_to(ROOT).as_posix(),'audit':fixed.with_suffix('.audit.json').relative_to(ROOT).as_posix(),'geometry':fixed.with_suffix('.geometry.json').relative_to(ROOT).as_posix()})
    assert rows[0]['sha256']==rows[1]['sha256'] and rows[0]['raw_sha256']==rows[1]['raw_sha256']
    (OUT/'build-audit.json').write_text(json.dumps({'identical':True,'results':rows,'inspected_hash_preserved':True},indent=2),encoding='utf8')
    print('TWO REBUILDS MATCH INSPECTED CANDIDATE',expected)
