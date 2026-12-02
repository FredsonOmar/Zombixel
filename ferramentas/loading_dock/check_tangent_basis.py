"""Independent tangent/UV derivative check on delivered triangles."""
from pathlib import Path
import importlib.util
import math
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_dock_audit_basis',ROOT/'ferramentas/hospital_corridors/validate.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def check(path):
    reader=audit.Audit(path)
    wrong_t=wrong_w=uv_degenerate=checked=0
    details=[]
    def dot(a,b): return sum(x*y for x,y in zip(a,b))
    def sub(a,b): return [x-y for x,y in zip(a,b)]
    def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    for mi,mesh in enumerate(reader.doc['meshes']):
        for primitive in mesh['primitives']:
            attrs=primitive['attributes']
            pos,norm,uv,tang=[reader.accessor(attrs[n]) for n in ['POSITION','NORMAL','TEXCOORD_0','TANGENT']]
            ids=[v[0] for v in reader.accessor(primitive['indices'])]
            for offset in range(0,len(ids),3):
                i,j,k=ids[offset:offset+3]
                e1,e2=sub(pos[j],pos[i]),sub(pos[k],pos[i])
                d1,d2=sub(uv[j],uv[i]),sub(uv[k],uv[i])
                det=d1[0]*d2[1]-d1[1]*d2[0]
                if abs(det)<1e-14:
                    uv_degenerate+=1
                    continue
                t=[(e1[a]*d2[1]-e2[a]*d1[1])/det for a in range(3)]
                b=[(e2[a]*d1[0]-e1[a]*d2[0])/det for a in range(3)]
                for index in (i,j,k):
                    n=norm[index]
                    projected=[t[a]-n[a]*dot(n,t) for a in range(3)]
                    length=math.sqrt(dot(projected,projected))
                    projected=[v/length for v in projected]
                    if dot(projected,tang[index][:3])<.98:
                        wrong_t+=1
                    if dot(cross(n,tang[index][:3]),b)*tang[index][3]<=0:
                        wrong_w+=1
                        if len(details)<5: details.append({'mesh':mi,'node':[n['name'] for n in reader.doc['nodes'] if n.get('mesh')==mi],'triangle':offset//3})
                    checked+=1
    return {'checked_corner_samples':checked,'wrong_t_direction':wrong_t,'wrong_w_sign':wrong_w,'degenerate_uv_triangles':uv_degenerate,'examples':details}


if __name__=='__main__':
    import json
    print(json.dumps(check(ROOT/'assets/environment_3d/loading_dock/plataforma_carga.glb'),indent=2))
