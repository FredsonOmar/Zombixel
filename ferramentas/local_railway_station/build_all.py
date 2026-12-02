"""Reproducible build -> audit raw -> guarded tangent correction -> strict final audit."""
from pathlib import Path
import subprocess,sys,json,hashlib
R=Path(__file__).resolve().parents[2]
D=R/'ferramentas/local_railway_station'; O=R/'output/local-railway-station'; M=R/'assets/environment_3d/local_railway_station/estacao_ferroviaria.glb'
def run(args):
 print('RUN',args,flush=True);subprocess.run([str(x) for x in args],cwd=R,check=True)
def main():
 if json.loads((D/'ownership.json').read_text(encoding='utf8'))['owner']!='water-tower-footbridge-continuous-structures':raise RuntimeError('claim mismatch')
 O.mkdir(parents=True,exist_ok=True)
 run(['C:/Program Files/Mixar/mixar.exe','-b','--threads','4','--factory-startup','--python-exit-code','5','--python',D/'build.py'])
 audit=R/'ferramentas/roadside_return_point/audit.py'
 run([sys.executable,audit,M,'--report',O/'audit-raw.json'])
 raw=json.loads((O/'audit-raw.json').read_text(encoding='utf8'))
 if raw['errors'] or raw['sha256']!=hashlib.sha256(M.read_bytes()).hexdigest():raise RuntimeError('raw audit failed')
 run([sys.executable,D/'fix_tangents.py'])
 run([sys.executable,audit,M,'--report',O/'audit.json'])
 final=json.loads((O/'audit.json').read_text(encoding='utf8'))
 if final['status']!='PASS' or final['sha256']!=hashlib.sha256(M.read_bytes()).hexdigest():raise RuntimeError('strict final audit failed')
 print('COMPLETE',final['sha256'])
if __name__=='__main__':main()
