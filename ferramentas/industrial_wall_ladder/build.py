"""Deterministic Y-up ladder; only fresh producer build directories."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
OWNER='workshop-shed-continuous-wall-ladder'
def claim():
 d=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
 if d.get('asset_id')!='industrial_wall_ladder' or d.get('owner')!=OWNER: raise ValueError('owner mismatch')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def build(directory):
 claim(); directory=directory.resolve(); allowed=(ROOT/'output/industrial-wall-ladder/producer/builds').resolve()
 if not directory.is_relative_to(allowed) or directory==allowed or directory.exists(): raise ValueError('unsafe/existing target')
 spec=importlib.util.spec_from_file_location('batch_builder',ROOT/'ferramentas/workshop_service_batch/build.py'); batch=importlib.util.module_from_spec(spec); spec.loader.exec_module(batch)
 a=batch.Author(); a.m.doc['nodes'][0]['name']='industrial_wall_ladder'
 def box(name,lo,hi,mat): a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],mat)
 box('Base',(-.75,0,-.3),(.75,.12,.5),a.dark)
 box('Painel',(-.6,.12,-.18),(.6,3.1,0),a.dark)
 for i,(x0,x1) in enumerate(((-.28,-.22),(.22,.28))):
  box(f'Montante_{i}',(x0,.2,.22),(x1,2.95,.28),a.paint)
  for j,y in enumerate((.55,2.65)): box(f'Afastador_{i}_{j}',(x0,y,0),(x1,y+.06,.22),a.paint)
 for i in range(8):
  y=.4+.3*i; box(f'Degrau_{i}',(-.22,y,.22),(.22,y+.04,.28),a.paint)
 claim(); directory.mkdir(parents=True,exist_ok=False); path=directory/'escada_vertical.glb'; raw=a.m.save(path)
 deps=[Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
 meta={'schema':1,'id':'industrial_wall_ladder','owner':OWNER,'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Analytic PBR','No structural or safety certification','No engine or human aesthetic approval']}
 (directory/'escada_vertical.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8'); claim(); print(json.dumps(meta))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);build(p.parse_args().directory)
