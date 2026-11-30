"""Closed continuous barrier shell, outward winding and negative controls."""
import sys,collections
import numpy as np
import geometry_common as c

def inspect(nodes):
    errors=[];records=[]
    if len(nodes)!=1 or nodes[0][0]!='generic concrete barrier':errors.append('expected one continuous barrier')
    for name,faces in nodes:
        edges=collections.Counter()
        for face in faces:
            pts=[tuple(v) for v in np.round(face,5)]
            for a,b in zip(pts,pts[1:]+pts[:1]):edges[(a,b)]+=1
        bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items())
        vol=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
        records.append({'node':name,'bad_edges':bad,'volume':vol,'triangles':len(faces)})
        if bad or vol<=0:errors.append('open/inverted shell '+name)
    return {'passed':not errors,'errors':errors,'shells':records}

def run(nodes):
    result=inspect(nodes);name,faces=nodes[0]
    controls={'missing_face':not inspect([(name,faces[:-1])])['passed'],'inverted_shell':not inspect([(name,faces[:,::-1])])['passed'],'duplicated_face':not inspect([(name,np.concatenate([faces,faces[:1]]))])['passed'],'extra_object':not inspect(nodes+[(name+'_duplicate',faces.copy())])['passed']}
    if not all(controls.values()):result['errors'].append('negative shell control failed')
    result.update(negative_controls=controls,tolerance_m=1e-5,limitations=['One concave boolean shell: welded edge consistency and signed volume, not a convex solid. No pairwise SAT or general self-intersection certification.','Finite ground/profile/recess coverage in geometry observer; no collision/impact/highway engineering claim.'])
    result['passed']=not result['errors'];return result
if __name__=='__main__':sys.exit(c.cli(run))
