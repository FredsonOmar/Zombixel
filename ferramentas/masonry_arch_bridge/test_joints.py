"""Convex-piece bridge joints and closure on transformed exported triangles."""
from pathlib import Path
import collections,hashlib,json,sys
import numpy as np
import geometry_common as common

def shell(faces):
    edges=collections.Counter()
    for tri in np.rint(faces/1e-6).astype(np.int64):
        points=[tuple(v) for v in tri]
        for a,b in zip(points,points[1:]+points[:1]):edges[(a,b)]+=1
    bad=sum(count!=1 or edges[(b,a)]!=1 for (a,b),count in list(edges.items()))
    volume=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
    return {'bad_directed_edges':bad,'signed_volume':volume,'passed':bad==0 and volume>1e-8}

def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else common.DEFAULT
    nodes=common.collect(path)
    # Exact existing observer, read-only; its geometry import is not executed.
    observer=common.load('arch_bridge_convex_contacts',common.ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py')
    controls=observer.controls();result=observer.inspect(nodes)
    shells=[{'node':name,**shell(faces)} for name,faces in nodes]
    negative=observer.inspect(nodes+[('NEGATIVE duplicate',nodes[0][1].copy())])
    assert not negative['passed'] and negative['positive_volume_pairs']
    result.update(shells=shells,model=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),synthetic_controls=controls,duplicate_control_rejected=True)
    result['passed']=result['passed'] and all(s['passed'] for s in shells)
    print(json.dumps(result,indent=2));return 0 if result['passed'] else 1

if __name__=='__main__':sys.exit(main())
