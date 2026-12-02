"""Independent exported mesh extraction and finite ray checks."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_gantry_glb_audit',ROOT/'ferramentas/hospital_corridors/validate.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


def extract(path):
    reader=audit.Audit(path);objects={}
    def visit(ni,parent):
        node=reader.doc['nodes'][ni]
        if 'matrix' in node:local=[[node['matrix'][c*4+r] for c in range(4)] for r in range(4)]
        else:
            x,y,z,w=node.get('rotation',[0,0,0,1]);s=node.get('scale',[1,1,1]);t=node.get('translation',[0,0,0])
            rot=[[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]]
            local=[[rot[r][c]*s[c] for c in range(3)]+[t[r]] for r in range(3)]+[[0,0,0,1]]
        mat=[[sum(parent[r][k]*local[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
        if 'mesh' in node:
            points=[];triangles=[]
            for prim in reader.doc['meshes'][node['mesh']]['primitives']:
                transformed=[]
                for pos in reader.accessor(prim['attributes']['POSITION']):
                    v=[sum(mat[r][c]*(list(pos)+[1])[c] for c in range(4)) for r in range(3)];transformed.append((v[0],-v[2],v[1]))
                points+=transformed
                ids=[i[0] for i in reader.accessor(prim['indices'])]
                triangles.extend(tuple(transformed[i] for i in ids[j:j+3]) for j in range(0,len(ids),3))
            objects[node['name']]={'lo':[min(p[i] for p in points) for i in range(3)],'hi':[max(p[i] for p in points) for i in range(3)],'triangles':triangles}
        for child in node.get('children',[]):visit(child,mat)
    identity=[[int(r==c) for c in range(4)] for r in range(4)]
    for n in reader.doc['scenes'][reader.doc.get('scene',0)]['nodes']:visit(n,identity)
    return reader,objects


def ray(origin,direction,triangles):
    def sub(a,b):return [x-y for x,y in zip(a,b)]
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    for a,b,c in triangles:
        e1,e2=sub(b,a),sub(c,a);h=cross(direction,e2);det=dot(e1,h)
        if abs(det)<1e-10:continue
        inv=1/det;s=sub(origin,a);u=inv*dot(s,h)
        if not -1e-7<=u<=1+1e-7:continue
        q=cross(s,e1);v=inv*dot(direction,q)
        if v< -1e-7 or u+v>1+1e-7:continue
        t=inv*dot(e2,q)
        if t>1e-7:return t
    return None
