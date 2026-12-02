"""Read-only GLB triangle observers for this production sequence, Y-up."""
from pathlib import Path
import hashlib,importlib.util,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def collect(path):
    audit=module('followon_road_audit',ROOT/'ferramentas/roadside_return_point/audit.py').RoadAudit(path)
    report=audit.run()
    if report['status']!='PASS' or report['errors'] or report['warnings']:raise ValueError(report['errors']+report['warnings'])
    objects={};doc=audit.doc;seen=set()
    def walk(i,parent):
        if i in seen:raise ValueError('Repeated node')
        seen.add(i);n=doc['nodes'][i]
        if 'matrix' in n:m=np.array(n['matrix']).reshape((4,4),order='F')
        else:
            x,y,z,w=n.get('rotation',[0,0,0,1]);m=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1.]])@np.diag([*n.get('scale',[1,1,1]),1]);m[:3,3]=n.get('translation',[0,0,0])
        world=parent@m
        if np.linalg.det(world[:3,:3])<=0:raise ValueError('Reflected transform')
        if 'mesh' in n:
            parts=[]
            for primitive in doc['meshes'][n['mesh']]['primitives']:
                assert primitive.get('mode',4)==4
                vertices=np.asarray(audit.accessor(primitive['attributes']['POSITION'])[1],float);vertices=(np.c_[vertices,np.ones(len(vertices))]@world.T)[:,:3]
                ids=np.asarray(audit.accessor(primitive['indices'])[1],int).reshape(-1,3);parts.append(vertices[ids])
            name=n['name'];assert name not in objects;objects[name]=np.concatenate(parts)
        for child in n.get('children',[]):walk(child,world)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
    return objects,report

def ray(tris,origin,direction):
    if not len(tris):return np.array([])
    origin=np.asarray(origin);direction=np.asarray(direction);a=tris[:,0];u=tris[:,1]-a;v=tris[:,2]-a;p=np.cross(np.broadcast_to(direction,u.shape),v);det=(u*p).sum(axis=1);ok=np.abs(det)>1e-12;safe=np.where(ok,det,1);d=origin-a;b=(d*p).sum(axis=1)/safe;q=np.cross(d,u);c=(q*direction).sum(axis=1)/safe;dist=(q*v).sum(axis=1)/safe
    return np.sort(dist[ok&(b>=-1e-8)&(c>=-1e-8)&(b+c<=1+1e-8)&(dist>=-1e-8)])

def heights(tris,x,z):return -ray(tris,[x,100,z],[0,-1,0])+100

def bounds(tris):return tris.reshape(-1,3).min(axis=0),tris.reshape(-1,3).max(axis=0)

def volume(tris):return float(np.einsum('ij,ij->i',tris[:,0],np.cross(tris[:,1],tris[:,2])).sum()/6)

def closed(tris):
    vertices=np.rint(tris/1e-5).astype(np.int64);edges={}
    for t in vertices:
        for a,b in [(t[0],t[1]),(t[1],t[2]),(t[2],t[0])]:
            a,b=tuple(a),tuple(b);key=tuple(sorted((a,b)));edges.setdefault(key,[]).append((a,b))
    return bool(edges) and all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values()) and volume(tris)>1e-8

def point_distance(points,tris):
    """Minimum point-to-triangle distance, including face interiors."""
    best=float('inf');a=tris[:,0];u=tris[:,1]-a;v=tris[:,2]-a;n=np.cross(u,v);n2=(n*n).sum(axis=1);uu=(u*u).sum(axis=1);uv=(u*v).sum(axis=1);vv=(v*v).sum(axis=1);det=uu*vv-uv*uv
    for point in points:
        w=point-a;wu=(w*u).sum(axis=1);wv=(w*v).sum(axis=1);b=(vv*wu-uv*wv)/np.where(np.abs(det)>1e-24,det,1);c=(uu*wv-uv*wu)/np.where(np.abs(det)>1e-24,det,1);inside=(b>=0)&(c>=0)&(b+c<=1)&(n2>1e-24)
        if inside.any():best=min(best,float(np.min(((w*n).sum(axis=1)**2/np.where(n2>0,n2,1))[inside])))
        for start,end in [(tris[:,0],tris[:,1]),(tris[:,1],tris[:,2]),(tris[:,2],tris[:,0])]:
            d=end-start;f=point-start;t=np.clip((f*d).sum(axis=1)/np.maximum((d*d).sum(axis=1),1e-24),0,1);best=min(best,float(np.min(((f-t[:,None]*d)**2).sum(axis=1))))
    return best**.5

def contact(first,second,tolerance=2e-5):
    if first is None or second is None:return False
    a,b=bounds(first);c,d=bounds(second)
    if np.any(np.maximum(c-b,a-d)>tolerance):return False
    for edges,surfaces in [(first,second),(second,first)]:
        for triangle in edges:
            for start,end in [(triangle[0],triangle[1]),(triangle[1],triangle[2]),(triangle[2],triangle[0])]:
                delta=end-start;length=np.linalg.norm(delta)
                if length>1e-12 and np.any(ray(surfaces,start,delta/length)<=length+1e-8):return True
    points=np.unique(first.reshape(-1,3),axis=0);other=np.unique(second.reshape(-1,3),axis=0)
    return min(point_distance(points,second),point_distance(other,first))<=tolerance

def alltri(objects):return np.concatenate(list(objects.values()))

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
