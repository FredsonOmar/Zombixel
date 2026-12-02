"""Offline audit of the two actual exports. No render or engine claim."""
from pathlib import Path
import sys, json, hashlib, io, math
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
from validate import Audit
from tangent_check import audit_tangent_basis

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    output=[]
    for state in ('conservado','envelhecido'):
        path=ROOT/'assets/environment_3d/soviet_housing'/f'bloco_baixo_video_{state}.glb'
        a=Audit(path); result=a.run()
        if result['errors']: raise ValueError(result['errors'])
        basis=audit_tangent_basis(a)
        if not basis['passed']: raise ValueError(basis)
        bad=0
        for mesh in a.doc['meshes']:
            for primitive in mesh['primitives']:
                at=primitive['attributes']; ns=a.accessor(at['NORMAL'])[1]; ts=a.accessor(at['TANGENT'])[1]
                for n,t in zip(ns,ts):
                    if abs(math.sqrt(sum(v*v for v in t[:3]))-1)>1e-4 or abs(sum(x*y for x,y in zip(n,t)))>1e-4 or abs(abs(t[3])-1)>1e-6: bad+=1
        if bad: raise ValueError(f'{bad} invalid tangent vectors')
        for im in a.doc['images']:
            with Image.open(io.BytesIO(bytes(a.view(im['bufferView'])[0]))) as img: img.load()
        output.append({'path':str(path),'sha256':sha(path),'triangles':a.stats['triangles'],'images_decoded':len(a.doc['images']),'tangent':basis,'validator_warnings':len(result['warnings'])})
    print(json.dumps(output,indent=2))
if __name__=='__main__': main()
