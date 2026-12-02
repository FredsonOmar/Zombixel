"""Original Y-up cantilever rack; exclusively fresh owned staging directories."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OWNER = 'workshop-shed-continuous-u-guard'
def claim():
    data = json.loads((HERE / 'ownership.json').read_text(encoding='utf8'))
    if data.get('asset_id') != 'industrial_u_guard' or data.get('owner') != OWNER:
        raise ValueError('owner mismatch')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def build(directory):
    claim()
    directory = directory.resolve()
    allowed = (ROOT / 'output/industrial-u-guard/builds').resolve()
    if not directory.is_relative_to(allowed) or directory == allowed: raise ValueError('unowned output')
    if directory.exists(): raise FileExistsError(directory)
    spec = importlib.util.spec_from_file_location('batch_builder', ROOT / 'ferramentas/workshop_service_batch/build.py')
    batch = importlib.util.module_from_spec(spec); spec.loader.exec_module(batch)
    a = batch.Author(); a.m.doc['nodes'][0]['name'] = 'industrial_u_guard'
    def box(name, lo, hi, material):
        a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],material)
    for i,(x0,x1) in enumerate(((-.85,-.65),(.65,.85))):
        box(f"Sapata_{i}",(x0-.08,0,-.18),(x1+.08,.08,.18),a.dark)
        box(f"Poste_{i}",(x0,.08,-.10),(x1,1.0,.10),a.paint)
        a.contact(f"Poste_{i}",f"Sapata_{i}")
    box("Travessa",(-.65,.80,-.10),(.65,1.0,.10),a.paint)
    for i in range(2): a.contact("Travessa",f"Poste_{i}",0)
    claim()
    directory.mkdir(parents=True,exist_ok=False)
    path = directory / 'defensa_u.glb'; raw = a.m.save(path)
    deps = [Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
    meta = {'schema':1,'id':'industrial_u_guard','owner':OWNER,'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'contacts':a.contacts,'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Analytic PBR; no texture maps','Artistic static representation; no structural certification','No engine, collision or human aesthetic acceptance']}
    (directory/'defensa_u.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    claim(); print(json.dumps({'path':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']}))
if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);build(parser.parse_args().directory)
