#!/usr/bin/env python3
"""World-space triangle inventory and configured ray samples, without Blender/Godot.
Usage: python ferramentas/rural_chapel/audit_geometry.py ASSET.glb [audit-queries.json]
Queries JSON: {"rays":[{"name":"...", "origin":[x,y,z], "direction":[x,y,z],
"max_distance":1.0, "expect_hit":true, "nodes":["exact node name"]}]}
Directions normalized internally; all active-scene triangles included if nodes omitted.
Samples alone do not prove support, closure, opening shape, or physical stability.
"""
import json, sys
from pathlib import Path
import numpy as np
from audit_glb import Audit, ROOT


def transform(node):
    if 'matrix' in node:
        assert not any(k in node for k in ('translation','rotation','scale')), 'matrix with TRS'
        m=np.array(node['matrix'],float).reshape(4,4,order='F')
    else:
        x,y,z,w=node.get('rotation',[0,0,0,1]); q=np.array([x,y,z,w],float); assert abs(np.linalg.norm(q)-1)<1e-4, 'non-unit rotation'
        r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        m=np.eye(4); m[:3,:3]=r@np.diag(node.get('scale',[1,1,1])); m[:3,3]=node.get('translation',[0,0,0])
    assert np.isfinite(m).all(), 'nonfinite transform'; return m


def triangles(a):
    doc=a.doc; nodes=doc.get('nodes',[]); scenes=doc.get('scenes',[]); assert scenes, 'no scenes'; scene=scenes[doc.get('scene',0)]; out=[]; visited=set()
    def walk(i,parent,ancestors):
        assert i not in ancestors and i not in visited, 'cycle or node reused'; visited.add(i); n=nodes[i]; m=parent@transform(n); name=n.get('name',f'node_{i}')
        if 'mesh' in n:
            mesh=doc['meshes'][n['mesh']]
            for p in mesh['primitives']:
                assert p.get('mode',4)==4 and not p.get('targets') and 'skin' not in n, 'unsupported primitive/morph/skin'
                xyz=a.arrays[p['attributes']['POSITION']].astype(float); xyz=(np.column_stack((xyz,np.ones(len(xyz))))@m.T)[:,:3]
                idx=a.arrays[p['indices']][:,0].astype(int) if 'indices' in p else np.arange(len(xyz)); assert len(idx)%3==0 and len(idx)>0 and idx.max()<len(xyz)
                out.append((name,xyz[idx.reshape(-1,3)]))
        for child in n.get('children',[]): walk(child,m,ancestors|{i})
    for i in scene.get('nodes',[]): walk(i,np.eye(4),set())
    return out


def ray_hit(tris,origin,direction,max_distance):
    o=np.array(origin,float); d=np.array(direction,float); assert np.isfinite(o).all() and np.isfinite(d).all() and max_distance>0
    length=np.linalg.norm(d); assert length>0; d/=length
    if len(tris)==0: return None
    e1=tris[:,1]-tris[:,0]; e2=tris[:,2]-tris[:,0]; h=np.cross(d,e2); det=np.einsum('ij,ij->i',e1,h); ok=np.abs(det)>1e-10; inv=np.zeros_like(det); inv[ok]=1/det[ok]; s=o-tris[:,0]; u=inv*np.einsum('ij,ij->i',s,h); q=np.cross(s,e1); v=inv*np.einsum('j,ij->i',d,q); t=inv*np.einsum('ij,ij->i',e2,q); ok &= (u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>=0)&(t<=max_distance)
    return float(t[ok].min()) if ok.any() else None


def main():
    assert len(sys.argv) in (2,3), __doc__; path=Path(sys.argv[1]); a=Audit(path); a.parse(); assert not a.errors, str(a.errors); parts=triangles(a); assert parts, 'no active scene geometry'
    inventory=[{'node':name,'triangles':len(t),'world_bounds':[t.min(axis=(0,1)).tolist(),t.max(axis=(0,1)).tolist()]} for name,t in parts]
    queries=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))['rays'] if len(sys.argv)==3 else []
    results=[]
    for q in queries:
        names=q.get('nodes'); selected=[t for name,t in parts if names is None or name in names]; assert selected, f'no geometry selected for {q["name"]}'
        if names is not None: assert set(names)<=set(n for n,_ in parts), 'unknown node name'
        hit=ray_hit(np.concatenate(selected),q['origin'],q['direction'],q['max_distance']); results.append({'query':q,'hit_distance':hit,'passed':(hit is not None)==q['expect_hit']})
    report={'asset':str(path),'sha256':a.stats['sha256'],'inventory':inventory,'samples':results,'status':'FAIL' if any(not r['passed'] for r in results) else ('PASS_SAMPLED_ONLY' if results else 'INVENTORY_ONLY'),'limitations':['Only explicitly configured rays are tested; no implicit shell, roof, opening, bell or step acceptance.','Finite rays are not proof of closure, support, collision or stability.']}
    out=ROOT/'output/rural-chapel/audit-geometry.json'; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8'); print(json.dumps(report,indent=2)); return int(report['status']=='FAIL')
if __name__=='__main__': sys.exit(main())
