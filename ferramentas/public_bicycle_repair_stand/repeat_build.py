"""Rebuild the existing stand twice with immutable source receipt."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/public-bicycle-repair-stand';EXE=Path(r'C:\Program Files\Mixar\mixar.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 deps=[ROOT/'ferramentas/public_bicycle_repair_stand'/n for n in ('build.py','geometry.py','ownership.json')]+[EXE]
 def snap():return {str(p):sha(p) for p in deps}
 snapshots=[snap()];runs=[];hashes=[]
 for name in ('repair_a.glb','repair_b.glb'):
  cmd=[str(EXE),'-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(deps[0]),'--',name]
  r=subprocess.run(cmd,capture_output=True);log=OUT/('verified-'+name+'.log');log.write_bytes(r.stdout+r.stderr);assert r.returncode==0
  runs.append({'command':cmd,'returncode':r.returncode,'log':log.name,'log_sha256':sha(log)});hashes.append(sha(OUT/name));snapshots.append(snap())
 assert snapshots[0]==snapshots[1]==snapshots[2] and hashes[0]==hashes[1]
 receipt={'passed':True,'sha256':hashes[0],'output_sha256':hashes,'snapshots':snapshots,'runs':runs,'limitations':'Same environment; bundled exporter and all OS/runtime libraries not independently inventoried.'}
 (OUT/'determinism.json').write_text(json.dumps(receipt,indent=2),encoding='utf8');print(json.dumps({'passed':True,'sha256':hashes[0],'exit_codes':[r['returncode'] for r in runs]}))
if __name__=='__main__':main()
