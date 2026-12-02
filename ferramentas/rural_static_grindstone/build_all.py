"""Fresh isolated staticgrindstone builds with explicit candidate acceptance, no engine use."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,sys,uuid
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent
OUT=(R/'output/rural-static-grindstone').resolve();STAGING=OUT/'staging'
RECIPE=('build.py','build_all.py','audit_export.py','test_geometry.py')
DEPENDENCIES=('ferramentas/campground_fire_pit/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name):
 s=importlib.util.spec_from_file_location('staticgrindstone_'+name,T/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def snapshot():return {'recipe_hashes':{n:sha(T/n) for n in RECIPE},'dependency_hashes':{n:sha(R/n) for n in DEPENDENCIES}}
def run(command,log,allowed=(0,)):
 p=subprocess.run([str(x) for x in command],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 actual=log if log.parent.is_dir() else OUT/('failed-build-'+uuid.uuid4().hex+'.log')
 actual.write_bytes(p.stdout)
 if p.returncode not in allowed:raise RuntimeError('command failed '+str(p.returncode)+': '+str(actual))
 return p.returncode
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();target=a.output.resolve()
 if target==STAGING or not target.is_relative_to(STAGING):raise ValueError('output must be a fresh child of staticgrindstone staging')
 if target.exists():raise FileExistsError('staging already exists')
 builder=load('build');token=builder.claim();before=snapshot()
 # The builder owns creating its fresh output, unlike older pipeline contracts.
 # Do not precreate target; its first write follows a second live identity check.
 builder.claim()
 run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',T/'build.py','--',target],target/'build.log')
 if builder.claim()!=token or snapshot()!=before:raise RuntimeError('claim or source changed during build')
 run([sys.executable,R/'ferramentas/roadside_return_point/audit.py',target/'raw.glb','--report',target/'raw-audit.json'],target/'raw-audit.log',(0,1))
 run([sys.executable,T/'audit_export.py',target/'raw.glb','--proof',target/'raw-audit.json','--output',target/'corrected.glb'],target/'correction.log')
 run([sys.executable,R/'ferramentas/roadside_return_point/audit.py',target/'corrected.glb','--report',target/'corrected-audit.json'],target/'corrected-audit.log')
 final=json.loads((target/'corrected-audit.json').read_text(encoding='utf8'));digest=sha(target/'corrected.glb')
 assert final['sha256']==digest and final['errors']==[] and final['warnings']==[]
 run([sys.executable,T/'test_geometry.py',target/'corrected.glb','--report',target/'geometry-check.json'],target/'geometry-check.log')
 geometry=json.loads((target/'geometry-check.json').read_text(encoding='utf8'));assert geometry['passed'] is True and geometry['sha256']==digest
 if builder.claim()!=token or snapshot()!=before:raise RuntimeError('claim or source changed before receipt')
 meta={'file':'corrected.glb','sha256':digest,'raw_sha256':sha(target/'raw.glb'),'method':'original local Mixar/bpy script geometry; three analytical scalar materials, no maps','meshes':len(final['geometry_evidence']['instances']),'triangles':sum(x['triangles'] for x in final['primitives']),'bounds_gltf_y_up':final['geometry_evidence']['bounds'],'sources':[],'status':'staging_not_published',**before}
 (target/'candidate.asset.json').write_text(json.dumps(meta,indent=2,allow_nan=False)+'\n',encoding='utf8')
 print('STAGING VERIFIED',digest,meta['meshes'],'meshes',meta['triangles'],'triangles',target)
if __name__=='__main__':main()
