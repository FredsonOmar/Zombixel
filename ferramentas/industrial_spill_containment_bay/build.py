"""Original static Y-up platform, generated only into fresh owned staging."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
OWNER='workshop-shed-continuous-spill-bay'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def claim():
 d=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
 if d.get('asset_id')!='industrial_spill_containment_bay' or d.get('owner')!=OWNER:raise ValueError('owner mismatch')
def build(directory):
 claim(); directory=directory.resolve(); allowed=(ROOT/'output/industrial-spill-containment-bay/rebuilds').resolve()
 if not directory.is_relative_to(allowed) or directory==allowed or directory.exists():raise ValueError('unowned or existing output')
 spec=importlib.util.spec_from_file_location('batch_builder',ROOT/'ferramentas/workshop_service_batch/build.py');batch=importlib.util.module_from_spec(spec);spec.loader.exec_module(batch)
 a=batch.Author();a.m.doc['nodes'][0]['name']='industrial_spill_containment_bay'
 def box(name,lo,hi,mat):a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],mat)
 box('floor',(-1,0,-.7),(1,.08,.7),a.dark)
 box('wall_front',(-1,.08,.62),(1,.32,.7),a.paint);box('wall_back',(-1,.08,-.7),(1,.32,-.62),a.paint)
 box('wall_left',(-1,.08,-.62),(-.92,.32,.62),a.paint);box('wall_right',(.92,.08,-.62),(1,.32,.62),a.paint)
 for i,(z0,z1) in enumerate(((-.52,-.46),(.46,.52))):box('ledge_'+str(i),(-.92,.20,z0),(.92,.24,z1),a.steel)
 for i in range(12):
  x=-.84+i*.14;box(f'slat_{i:02d}',(x,.24,-.52),(x+.08,.28,.52),a.steel)
 claim();directory.mkdir(parents=True,exist_ok=False);path=directory/'plataforma_contencao.glb';raw=a.m.save(path)
 deps=[Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
 meta={'schema':1,'id':'industrial_spill_containment_bay','owner':OWNER,'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Original analytic scalar PBR, no texture maps','Static artistic model; no engineering or containment certification','No engine integration or human aesthetic acceptance']}
 (directory/'plataforma_contencao.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8');print(json.dumps({'path':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);build(p.parse_args().directory)
