"""Compare transformed NORMAL attributes to actual world triangle winding."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import geometry_common as c

def alignment(points,normals,ids):
    triangles=points[ids.reshape(-1,3)];face=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]);length=np.linalg.norm(face,axis=1)
    if np.any(length<1e-12):return {'passed':False,'corners':len(ids),'bad_corners':len(ids),'min_alignment':-1}
    face/=length[:,None];normal=normals[ids.reshape(-1,3)];normal/=np.linalg.norm(normal,axis=2)[:,:,None]
    values=np.einsum('ij,ikj->ik',face,normal)
    return {'passed':bool(np.all(values>.9999)),'corners':int(values.size),'bad_corners':int(np.sum(values<=.9999)),'min_alignment':float(values.min())}

def inspect(path):
    m=c.load('dovecote_normal_parser',c.ROOT/'ferramentas/fuel_station/validate.py');transforms=c.load('dovecote_normal_transforms',c.ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    a=m.Audit(path);resource=a.run();errors=list(resource['errors'])+list(resource['warnings']);records=[];negative=[];seen=set()
    def visit(index,parent):
        if index in seen:raise ValueError('Cyclic or multiply-parented node')
        seen.add(index);node=a.doc['nodes'][index];matrix=parent@transforms.local_matrix(node)
        if np.linalg.det(matrix[:3,:3])<=0:raise ValueError('Reflected/singular transform outside this authoring recipe')
        if 'mesh' in node:
            for p in a.doc['meshes'][node['mesh']]['primitives']:
                attrs=p['attributes'];points=np.asarray(a.accessor(attrs['POSITION'])[1],float)@matrix[:3,:3].T+matrix[:3,3]
                normals=np.asarray(a.accessor(attrs['NORMAL'])[1],float)@np.linalg.inv(matrix[:3,:3])
                ids=np.asarray(a.accessor(p['indices'])[1],int).reshape(-1)
                proof=alignment(points,normals.copy(),ids);records.append(dict(node=node.get('name'),**proof))
                negative.append(not alignment(points,-normals.copy(),ids)['passed'])
        for child in node.get('children',[]):visit(child,matrix)
    for i in a.doc['scenes'][a.doc.get('scene',0)]['nodes']:visit(i,np.eye(4))
    if len(records)!=24 or not all(r['passed'] for r in records):errors.append('NORMAL differs from world triangle winding')
    if not all(negative):errors.append('inverted normal negative not rejected')
    return {'passed':not errors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'errors':errors,'primitives':records,'checked_corners':sum(r['corners'] for r in records),'inverted_attribute_controls':negative,'limitations':['Positive determinant authoring transforms, inverse-transpose normals and actual world-space triangle winding, not engine/render acceptance.']}
if __name__=='__main__':
    r=inspect(Path(sys.argv[1]));print(json.dumps(r));sys.exit(0 if r['passed'] else 1)
