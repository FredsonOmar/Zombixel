"""Original Y-up cantilever rack; exclusively fresh owned staging directories."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OWNER = 'workshop-shed-continuous-cantilever-rack'
def claim():
    data = json.loads((HERE / 'ownership.json').read_text(encoding='utf8'))
    if data.get('asset_id') != 'industrial_cantilever_rack' or data.get('owner') != OWNER:
        raise ValueError('owner mismatch')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def build(directory):
    claim()
    directory = directory.resolve()
    allowed = (ROOT / 'output/industrial-cantilever-rack/rebuilds').resolve()
    if not directory.is_relative_to(allowed) or directory == allowed: raise ValueError('unowned output')
    if directory.exists(): raise FileExistsError(directory)
    spec = importlib.util.spec_from_file_location('batch_builder', ROOT / 'ferramentas/workshop_service_batch/build.py')
    batch = importlib.util.module_from_spec(spec); spec.loader.exec_module(batch)
    a = batch.Author(); a.m.doc['nodes'][0]['name'] = 'industrial_cantilever_rack'
    def box(name, lo, hi, material):
        a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],material)
    for i,(x0,x1) in enumerate(((-.95,-.75),(.75,.95))):
        box(f'Pe_{i}',(x0,0,-.3),(x1,.12,1.1),a.dark)
        box(f'Coluna_{i}',(x0,.12,-.2),(x1,2.5,0),a.paint)
        a.contact(f'Coluna_{i}',f'Pe_{i}')
        for j,(y0,y1) in enumerate(((.65,.77),(1.35,1.47),(2.05,2.17))):
            box(f'Braco_{i}_{j}',(x0,y0,0),(x1,y1,1),a.paint)
            a.contact(f'Braco_{i}_{j}',f'Coluna_{i}',2)
    for i,(y0,y1) in enumerate(((.35,.47),(2.3,2.42))):
        box(f'Travessa_{i}',(-.75,y0,-.2),(.75,y1,0),a.steel)
        for j in range(2): a.contact(f'Travessa_{i}',f'Coluna_{j}',0)
    claim()
    directory.mkdir(parents=True,exist_ok=False)
    path = directory / 'estante_cantilever.glb'; raw = a.m.save(path)
    deps = [Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
    meta = {'schema':1,'id':'industrial_cantilever_rack','owner':OWNER,'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'contacts':a.contacts,'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Analytic PBR; no texture maps','Artistic static representation; no structural certification','No engine, collision or human aesthetic acceptance']}
    (directory/'estante_cantilever.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    claim(); print(json.dumps({'path':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']}))
if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);build(parser.parse_args().directory)
