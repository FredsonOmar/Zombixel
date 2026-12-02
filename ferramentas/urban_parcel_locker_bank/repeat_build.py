"""Two real local builds, source identities and return codes; no generated fixtures."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/urban-parcel-locker-bank';EXE=Path(r'C:\Program Files\Mixar\mixar.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 deps=[ROOT/'ferramentas/urban_parcel_locker_bank/build.py',ROOT/'ferramentas/urban_parcel_locker_bank/ownership.json',EXE]
 def snapshot():return {str(p):sha(p) for p in deps}
 snapshots=[snapshot()];runs=[];hashes=[]
 for name in ('locker_a.glb','locker_b.glb'):
  cmd=[str(EXE),'-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(deps[0]),'--',name]
  r=subprocess.run(cmd,capture_output=True);log=OUT/('verified-'+name+'.log');log.write_bytes(r.stdout+r.stderr)
  runs.append({'command':cmd,'returncode':r.returncode,'log':log.name,'log_sha256':sha(log)});assert r.returncode==0
  hashes.append(sha(OUT/name));snapshots.append(snapshot())
 assert snapshots[0]==snapshots[1]==snapshots[2] and hashes[0]==hashes[1]
 r={'passed':True,'sha256':hashes[0],'output_sha256':hashes,'snapshots':snapshots,'runs':runs,'limitations':'Same local environment only; bundled exporter/runtime not independently inventoried by this receipt.'}
 (OUT/'determinism.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps({'passed':True,'sha256':hashes[0],'build_exit_codes':[x['returncode'] for x in runs]}))
if __name__=='__main__':main()
