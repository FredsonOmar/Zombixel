"""Build into staging, audit raw, correct only measured defect, audit final."""
from pathlib import Path
import subprocess,sys,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'output/public-restroom-pavilion';T=R/'ferramentas/public_restroom_pavilion'
def run(args,ok=(0,)):
 p=subprocess.run(args,cwd=R)
 if p.returncode not in ok:raise RuntimeError('command failed: '+str(args))
def main():
 run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(T/'build.py')])
 run([sys.executable,str(R/'ferramentas/roadside_return_point/audit.py'),str(O/'raw.glb'),'--report',str(O/'raw-audit.json')],(0,1))
 run([sys.executable,str(T/'audit_export.py')])
 run([sys.executable,str(R/'ferramentas/roadside_return_point/audit.py'),str(O/'corrected.glb'),'--report',str(O/'corrected-audit.json')])
 run([sys.executable,str(T/'test_geometry.py'),str(O/'corrected.glb'),'--report',str(O/'geometry-check.json')])
 run([sys.executable,str(T/'validate_joints.py'),str(O/'corrected.glb'),'--report',str(O/'joint-check.json')])
 report=json.loads((O/'corrected-audit.json').read_text(encoding='utf-8'))
 sources=json.loads((O/'source-provenance.json').read_text(encoding='utf-8'))
 for source in sources:
  if hashlib.sha256((R/source['path']).read_bytes()).hexdigest()!=source['sha256']:raise ValueError('PBR source changed')
 meta={'file':'corrected.glb','sha256':report['sha256'],'method':'original geometry authored by local Mixar/bpy script','meshes':len(report['geometry_evidence']['instances']),'triangles':sum(p['triangles'] for p in report['primitives']),'bounds_gltf_y_up':report['geometry_evidence']['bounds'],'sources':sources,'status':'staging_not_published','recipe_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [T/'build.py',T/'build_all.py',T/'audit_export.py',T/'test_geometry.py',T/'validate_joints.py']}}
 dependencies=['ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py','ferramentas/plaza_clock_tower/roof_check.py']
 meta['dependency_hashes']={name:hashlib.sha256((R/name).read_bytes()).hexdigest() for name in dependencies}
 (O/'candidate.asset.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
