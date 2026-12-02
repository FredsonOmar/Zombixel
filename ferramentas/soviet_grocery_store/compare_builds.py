"""Diagnose byte differences between two isolated deterministic rebuilds."""
from pathlib import Path
import importlib.util, json, hashlib, sys
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('glb_audit',ROOT/'ferramentas/soviet_housing/validate.py')
mod=importlib.util.module_from_spec(spec); sys.modules[spec.name]=mod; spec.loader.exec_module(mod)
a_path=ROOT/'output/soviet-grocery-store/staging/determinism-a.glb'
b_path=ROOT/'output/soviet-grocery-store/staging/soviet_grocery_store.glb'
a=mod.Audit(a_path); a.run(); b=mod.Audit(b_path); b.run()
labels={}
for mi,m in enumerate(a.doc.get('meshes',[])):
    for pi,p in enumerate(m.get('primitives',[])):
        for name,index in p.get('attributes',{}).items(): labels.setdefault(index,[]).append(f'mesh{mi}/prim{pi}/{name}')
        if 'indices' in p: labels.setdefault(p['indices'],[]).append(f'mesh{mi}/prim{pi}/indices')
for i in range(len(a.doc.get('accessors',[]))):
    aa,av=a.accessor(i); ba,bv=b.accessor(i)
    if av==bv: continue
    diffs=[(j,x,y) for j,(x,y) in enumerate(zip(av,bv)) if x!=y]
    absmax=max((abs(xc-yc) for _,x,y in diffs for xc,yc in zip(x,y)),default=0)
    print(json.dumps({'accessor':i,'labels':labels.get(i,[]),'count':len(av),'changed':len(diffs),'max_abs_delta':absmax,'sample':diffs[:3]},ensure_ascii=False))
print('SHA256',hashlib.sha256(a_path.read_bytes()).hexdigest(),hashlib.sha256(b_path.read_bytes()).hexdigest())
