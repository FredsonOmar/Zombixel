"""Independent, read-only GLB audit. Run: python ferramentas/workshop_interior/test_assets.py

Exit 0 only if executed checks pass; 1 for failures/incomplete checks; 2 if absent.
No renderer/physics claims. Geometry and UV/tangent checks operate on the exported
GLB, not Blender's source scene. Report: output/workshop-interior/audit.json.
"""
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/workshop_interior/interior_oficina.glb'
REPORT = ROOT / 'output/workshop-interior/audit.json'
EPS = 1e-5
AREA_EPS = 1e-10


def add(a, b): return tuple(x+y for x, y in zip(a,b))
def sub(a, b): return tuple(x-y for x, y in zip(a,b))
def mul(a, s): return tuple(x*s for x in a)
def dot(a, b): return sum(x*y for x,y in zip(a,b))
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a): return math.sqrt(dot(a,a))
def unit(a):
    n = norm(a)
    return mul(a, 1/n) if n else (0,0,0)
def mm(a,b): return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def identity(): return [[float(i == j) for j in range(4)] for i in range(4)]
def transform(m,p): return tuple(sum(m[i][j]*p[j] for j in range(3))+m[i][3] for i in range(3))
def linear(m,p): return tuple(sum(m[i][j]*p[j] for j in range(3)) for i in range(3))
def det3(m): return dot(m[0][:3], cross(m[1][:3], m[2][:3]))
def normal_matrix(m,n):
    # Cofactor matrix divided by determinant = inverse transpose.
    d = det3(m)
    if abs(d) < 1e-15: raise ValueError('singular node transform')
    cols = [tuple(m[i][j] for i in range(3)) for j in range(3)]
    c = [cross(cols[1],cols[2]),cross(cols[2],cols[0]),cross(cols[0],cols[1])]
    return unit(tuple(sum(c[j][i]*n[j] for j in range(3))/d for i in range(3)))


def node_matrix(node):
    if 'matrix' in node:
        v = node['matrix']
        return [[v[j*4+i] for j in range(4)] for i in range(4)]
    x,y,z,w = node.get('rotation',[0,0,0,1]); s = node.get('scale',[1,1,1]); t = node.get('translation',[0,0,0])
    r = [[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[r[i][j]*s[j] if j<3 else t[i] for j in range(4)] for i in range(3)] + [[0,0,0,1]]


class GLB:
    def __init__(self, path):
        raw = path.read_bytes(); self.sha = hashlib.sha256(raw).hexdigest()
        if len(raw)<12: raise ValueError('truncated GLB')
        magic,version,length = struct.unpack_from('<4sII',raw)
        if magic != b'glTF' or version != 2 or length != len(raw): raise ValueError('invalid GLB header/length')
        chunks = {}; off=12
        while off < len(raw):
            if off+8>len(raw): raise ValueError('truncated chunk header')
            n, typ = struct.unpack_from('<II',raw,off); off+=8
            if off+n>len(raw): raise ValueError('truncated chunk')
            chunks.setdefault(typ,[]).append(raw[off:off+n]); off+=n
        self.doc=json.loads(chunks[0x4e4f534a][0]); self.bin=chunks.get(0x004e4942,[b''])[0]
        buffers=self.doc.get('buffers',[])
        if len(buffers)!=1 or 'uri' in buffers[0] or buffers[0]['byteLength']>len(self.bin): raise ValueError('external/missing buffer not supported')
    def accessor(self, idx):
        a=self.doc['accessors'][idx]
        if 'sparse' in a or 'bufferView' not in a: raise ValueError('sparse or implicit accessor unsupported')
        v=self.doc['bufferViews'][a['bufferView']]
        if v.get('buffer',0)!=0: raise ValueError('external buffer unsupported')
        formats={5120:('b',1),5121:('B',1),5122:('h',2),5123:('H',2),5125:('I',4),5126:('f',4)}
        fmt,size=formats[a['componentType']]; count={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        stride=v.get('byteStride',size*count); base=v.get('byteOffset',0)+a.get('byteOffset',0)
        if stride<size*count or base<0 or (a['count'] and base+(a['count']-1)*stride+size*count>v.get('byteOffset',0)+v['byteLength']) or v.get('byteOffset',0)+v['byteLength']>len(self.bin): raise ValueError('accessor out of bounds')
        out=[]
        for i in range(a['count']):
            row=struct.unpack_from('<'+fmt*count,self.bin,base+i*stride)
            if a.get('normalized') and fmt!='f':
                bits=size*8; signed=fmt in 'bh'; denom=(1<<(bits-1))-1 if signed else (1<<bits)-1
                row=tuple(max(-1.0,x/denom) for x in row)
            out.append(row[0] if count==1 else row)
        return out
    def instances(self):
        doc=self.doc; nodes=doc.get('nodes',[]); scenes=doc.get('scenes',[])
        if not scenes: raise ValueError('no scene')
        result=[]
        def walk(i,parent,stack):
            if i in stack: raise ValueError('node cycle')
            n=nodes[i]; m=mm(parent,node_matrix(n)); stack=stack|{i}
            if 'mesh' in n:
                if 'skin' in n: raise ValueError('skinned meshes unsupported')
                result.append((n.get('name',f'node_{i}'),n['mesh'],m))
            for c in n.get('children',[]): walk(c,m,stack)
        for i in scenes[doc.get('scene',0)]['nodes']: walk(i,identity(),set())
        return result


def signed_area(poly): return sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))/2 if len(poly)>=3 else 0

def overlap_area(a,b):
    # Convex triangle clip; the position tolerance also applies to projected edges.
    if signed_area(b)<0: b=list(reversed(b))
    out=list(a)
    for i in range(3):
        p,q=b[i],b[(i+1)%3]; e=(q[0]-p[0],q[1]-p[1]); el=math.hypot(*e)
        def side(v): return e[0]*(v[1]-p[1])-e[1]*(v[0]-p[0])
        inp=out; out=[]
        if not inp: break
        prev=inp[-1]; dp=side(prev)
        for cur in inp:
            dc=side(cur); inside=dc>=-EPS*el; pin=dp>=-EPS*el
            if inside != pin and abs(dp-dc)>1e-30:
                t=dp/(dp-dc); out.append((prev[0]+t*(cur[0]-prev[0]),prev[1]+t*(cur[1]-prev[1])))
            if inside: out.append(cur)
            prev,dp=cur,dc
    return abs(signed_area(out))

def coplanar_overlap(a,b):
    na=unit(cross(sub(a[1],a[0]),sub(a[2],a[0]))); nb=unit(cross(sub(b[1],b[0]),sub(b[2],b[0])))
    if dot(na,nb)<0.99999 or max(abs(dot(na,sub(p,a[0]))) for p in b)>EPS: return 0.0
    axis=max(range(3),key=lambda i:abs(na[i])); proj=lambda tri:[tuple(p[k] for k in range(3) if k!=axis) for p in tri]
    return overlap_area(proj(a),proj(b))

def supported(bottom, top, overlap):
    return abs(bottom-top)<=EPS and overlap>AREA_EPS


def contact_probe(child_tris, support_tris, axis):
    """Test a declared positive-axis contact using real exported surface samples.

    Nine interior points in the shared projected footprint, not an engineering
    or exhaustive coverage certificate. The required support identity is explicit.
    """
    if not child_tris or not support_tris:
        return False
    axes=[k for k in range(3) if k!=axis]
    cb=[min(p[axis] for t in child_tris for p in t),max(p[axis] for t in child_tris for p in t)]
    sb=[min(p[axis] for t in support_tris for p in t),max(p[axis] for t in support_tris for p in t)]
    if abs(cb[0]-sb[1])>EPS:
        return False
    ranges=[]
    for k in axes:
        low=max(min(p[k] for t in child_tris for p in t),min(p[k] for t in support_tris for p in t))
        high=min(max(p[k] for t in child_tris for p in t),max(p[k] for t in support_tris for p in t))
        if high-low<.006:
            return False
        ranges.append((low,high))
    def has_face(tris, a, b, direction, plane):
        for tri in tris:
            n=unit(cross(sub(tri[1],tri[0]),sub(tri[2],tri[0])))
            if n[axis]*direction<.99 or any(abs(p[axis]-plane)>EPS for p in tri):
                continue
            projected=[(p[axes[0]],p[axes[1]]) for p in tri]
            (x0,y0),(x1,y1),(x2,y2)=projected
            den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
            if abs(den)<1e-12:continue
            u=((y1-y2)*(a-x2)+(x2-x1)*(b-y2))/den
            v=((y2-y0)*(a-x2)+(x0-x2)*(b-y2))/den
            if min(u,v,1-u-v)>=-1e-6:return True
        return False
    return all(has_face(child_tris,ranges[0][0]+fx*(ranges[0][1]-ranges[0][0]),ranges[1][0]+fz*(ranges[1][1]-ranges[1][0]),-1,cb[0]) and
               has_face(support_tris,ranges[0][0]+fx*(ranges[0][1]-ranges[0][0]),ranges[1][0]+fz*(ranges[1][1]-ranges[1][0]),1,sb[1])
               for fx in (.25,.5,.75) for fz in (.25,.5,.75))


def translated(tris,axis,delta):
    return [[tuple(p[k]+(delta if k==axis else 0) for k in range(3)) for p in tri] for tri in tris]


def ray_height(x,z,tri):
    # Vertical ray/triangle intersection projected onto the glTF XZ plane.
    a,b,c=tri; den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
    if abs(den)<1e-14: return None
    u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
    v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den
    if min(u,v,1-u-v)<-1e-9: return None
    return u*a[1]+v*b[1]+(1-u-v)*c[1]


def controls():
    t=[(0,0,0),(1,0,0),(0,1,0)]
    return {'duplicate_coplanar':coplanar_overlap(t,t)>0.4,
            'partial_coplanar':coplanar_overlap(t,[(.25,0,0),(1.25,0,0),(.25,1,0)])>AREA_EPS,
            'separated_coplanar':coplanar_overlap(t,[(2,0,0),(3,0,0),(2,1,0)])<=AREA_EPS,
            'support_present':supported(0,0,1), 'support_removed':not supported(0,0,0),
            'support_raised':not supported(EPS*2,0,1), 'support_buried':not supported(-EPS*2,0,1),
            'degenerate_triangle':norm(cross(sub(t[0],t[0]),sub(t[2],t[0])))<=AREA_EPS,
            'handedness_flip':dot(cross((0,0,1),(1,0,0)),(0,1,0))*(-1)<0}


def audit(path):
    glb=GLB(path); issues=[]; triangles=[]; objects={}; counts={'instances':0,'triangles':0,'vertices':0,'uv_triangles':0,'tangent_corners':0,'mirrored_instances':0}
    def issue(kind, detail):
        if len(issues)<200: issues.append({'kind':kind,'detail':detail})
    for name, mesh_idx, matrix in glb.instances():
        counts['instances']+=1; det=det3(matrix)
        if abs(det)<1e-15: issue('transform',name+' singular'); continue
        if det<0: counts['mirrored_instances']+=1
        mesh=glb.doc['meshes'][mesh_idx]
        if mesh.get('weights'): raise ValueError('morph weights unsupported')
        for pi,prim in enumerate(mesh['primitives']):
            tag=f'{name}/mesh{mesh_idx}/primitive{pi}'
            if prim.get('mode',4)!=4 or 'targets' in prim: raise ValueError(tag+' unsupported primitive mode/morph')
            attrs=prim['attributes']; pos=glb.accessor(attrs['POSITION']); nor=glb.accessor(attrs['NORMAL']) if 'NORMAL' in attrs else None
            uv=glb.accessor(attrs['TEXCOORD_0']) if 'TEXCOORD_0' in attrs else None
            tan=glb.accessor(attrs['TANGENT']) if 'TANGENT' in attrs else None
            if nor is None: issue('missing_normal',tag)
            if uv is None: issue('missing_uv',tag)
            if tan is None: issue('missing_tangent',tag)
            if any(x is not None and len(x)!=len(pos) for x in (nor,uv,tan)): raise ValueError(tag+' attribute count mismatch')
            if any(not all(math.isfinite(v) for v in row) for arr in (pos,nor,uv,tan) if arr is not None for row in arr): raise ValueError(tag+' non-finite attribute')
            idx=glb.accessor(prim['indices']) if 'indices' in prim else list(range(len(pos)))
            if len(idx)%3 or any(not isinstance(i,int) or i<0 or i>=len(pos) for i in idx): raise ValueError(tag+' invalid triangle indices')
            world=[transform(matrix,p) for p in pos]; counts['vertices']+=len(pos)
            obj=objects.setdefault(name,[])
            for j in range(0,len(idx),3):
                ids=idx[j:j+3]; p=[world[i] for i in ids]; cr=cross(sub(p[1],p[0]),sub(p[2],p[0])); mag=norm(cr); counts['triangles']+=1
                if mag<=AREA_EPS: issue('degenerate',f'{tag} triangle {j//3}'); continue
                face=unit(cr); triangles.append((name,p)); obj.append(p)
                if nor:
                    for i in ids:
                        n=normal_matrix(matrix,nor[i]); alignment=dot(n,face)*(1 if det>0 else -1)
                        if alignment < -0.01 or norm(n)<0.99: issue('normal',f'{tag} triangle {j//3} corner {i} alignment {alignment:.5g}')
                if uv:
                    u=[uv[i] for i in ids]; du1=u[1][0]-u[0][0]; dv1=u[1][1]-u[0][1]; du2=u[2][0]-u[0][0]; dv2=u[2][1]-u[0][1]; d=du1*dv2-du2*dv1; counts['uv_triangles']+=1
                    if abs(d)<1e-12: issue('degenerate_uv',f'{tag} triangle {j//3}'); continue
                    if nor and tan:
                        e1=sub(p[1],p[0]); e2=sub(p[2],p[0]); td=mul(sub(mul(e1,dv2),mul(e2,dv1)),1/d); bd=mul(sub(mul(e2,du1),mul(e1,du2)),1/d)
                        for i in ids:
                            n=normal_matrix(matrix,nor[i]); tv=linear(matrix,tan[i][:3]); t=unit(tv); w=tan[i][3]*(1 if det>0 else -1); counts['tangent_corners']+=1
                            if abs(norm(nor[i])-1)>0.001 or abs(norm(tan[i][:3])-1)>0.001 or abs(norm(n)-1)>0.001 or abs(dot(n,t))>0.01 or abs(abs(tan[i][3])-1)>0.001 or dot(t,unit(td))<0.1 or dot(cross(n,t),bd)*w<=0: issue('tangent',f'{tag} triangle {j//3} corner {i}')
    if not counts['triangles']: issue('empty','no triangles in active scene')
    # AABB broad phase, then same-facing coplanar triangle intersection only.
    bounds={name:([min(p[k] for tri in ts for p in tri) for k in range(3)],[max(p[k] for tri in ts for p in tri) for k in range(3)]) for name,ts in objects.items() if ts}
    names=sorted(bounds); pairs=0; tested=0; truncated=False
    for i,a in enumerate(names):
        for b in names[i+1:]:
            lo,hi=bounds[a]; blo,bhi=bounds[b]
            if any(hi[k]<blo[k]-EPS or bhi[k]<lo[k]-EPS for k in range(3)): continue
            pairs+=1
            for ta in objects[a]:
                for tb in objects[b]:
                    tested+=1
                    if tested>2000000: truncated=True; break
                    if any(max(p[k] for p in ta)<min(p[k] for p in tb)-EPS or max(p[k] for p in tb)<min(p[k] for p in ta)-EPS for k in range(3)): continue
                    area=coplanar_overlap(ta,tb)
                    if area>max(AREA_EPS,EPS*EPS*4): issue('coplanar_overlap',f'{a} / {b}, projected area {area:.8g}')
                if truncated: break
            if truncated: break
        if truncated: break
    if truncated: issue('incomplete','coplanar test exceeded 2,000,000 triangle pairs')
    # Diagnostic only: five vertical samples at each object's AABB bottom.
    # These do not establish footprint coverage or the identity of the support.
    samples={}
    for a in names:
        lo,hi=bounds[a]; hits=[]
        for fx,fz in ((.5,.5),(.25,.25),(.25,.75),(.75,.25),(.75,.75)):
            x=lo[0]+fx*(hi[0]-lo[0]); z=lo[2]+fz*(hi[2]-lo[2]); found=[]
            for b in names:
                if a==b: continue
                bl,bh=bounds[b]
                if not (bl[0]-EPS<=x<=bh[0]+EPS and bl[2]-EPS<=z<=bh[2]+EPS and bl[1]-EPS<=lo[1]<=bh[1]+EPS): continue
                if any((h is not None and abs(h-lo[1])<=EPS) for h in (ray_height(x,z,t) for t in objects[b])): found.append(b)
            hits.append(found)
        samples[a]=hits
    checks=controls()
    for name,ok in checks.items():
        if not ok: issue('negative_control',name)
    meta=json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
    if meta['sha256']!=glb.sha:issue('metadata','model hash differs')
    if set(meta['pieces'])!=set(objects):issue('inventory','piece contract differs from active meshes')
    contacts=[]
    for contract in meta['contacts']:
        c,s,axis=contract['child'],contract['support'],contract['axis']
        ct,st=objects.get(c,[]),objects.get(s,[])
        ok=contact_probe(ct,st,axis)
        neg=[not contact_probe(ct,[],axis),not contact_probe(translated(ct,axis,.002),st,axis),not contact_probe(translated(ct,axis,-.002),st,axis)]
        lateral=(axis+1)%3
        neg.append(not contact_probe(translated(ct,lateral,20),st,axis))
        contacts.append({**contract,'passed':ok,'removed_gap_penetration_lateral_controls':neg})
        if not ok:issue('required_contact',f'{c} / {s} axis {axis}')
        if not all(neg):issue('contact_negative_control',f'{c} / {s}')
    floor_bound=bounds.get('Piso')
    if not floor_bound or abs(floor_bound[0][1]-meta['floor_datum'])>EPS or abs(floor_bound[1][1]-meta['floor_top'])>EPS:
        issue('ground','floor datum or top differs')
    volumes={}
    for name,tris in objects.items():
        volume=sum(dot(t[0],cross(t[1],t[2])) for t in tris)/6
        volumes[name]=volume
        if volume<=0:issue('closed_volume',name)
        edges={}
        for tri in tris:
            points=[tuple(round(v,6) for v in p) for p in tri]
            for a,b in zip(points,points[1:]+points[:1]):
                key=tuple(sorted((a,b)))
                edges[key]=edges.get(key,0)+1
        if any(n!=2 for n in edges.values()):issue('open_or_nonmanifold_mesh',name)
    # Disjoint AABBs prove no positive volume intersection; tiny rounded edges
    # cannot turn a disjoint bounding pair into a hidden interpenetration.
    volumetric_pairs=0
    for i,a in enumerate(names):
        for b in names[i+1:]:
            volumetric_pairs+=1
            alo,ahi=bounds[a];blo,bhi=bounds[b]
            if all(min(ahi[k],bhi[k])-max(alo[k],blo[k])>EPS for k in range(3)):
                issue('positive_AABB_overlap',a+' / '+b)
    import io
    from PIL import Image
    images=[]
    for image in glb.doc.get('images',[]):
        view=glb.doc['bufferViews'][image['bufferView']];base=view.get('byteOffset',0)
        with Image.open(io.BytesIO(glb.bin[base:base+view['byteLength']])) as decoded:
            decoded.load();images.append({'size':list(decoded.size),'mode':decoded.mode})
    if meta['meshes']!=counts['instances'] or meta['triangles']!=counts['triangles']:issue('counts','metadata differs')
    return {'schema':2,'model':str(path),'sha256':glb.sha,'passed':not issues and bool(objects),'counts':counts,'decoded_images':images,'coplanar_object_pairs':pairs,'coplanar_triangle_pairs_examined':tested,'support_ray_samples':samples,'negative_controls':checks,'declared_contacts':contacts,'volumetric_pairs':volumetric_pairs,'signed_volumes':volumes,'issues':issues,'issue_list_cap':200,'bounds':bounds,'support_status':'Declared child/support identities tested with nine face samples each and four mutated controls per contact','limitations':['Finite support samples are not engineering, continuous swept collision or navigation certification.','AABBs conservatively reject volumetric overlap; same-facing coplanar faces checked separately.','No gameplay, physics, Godot import, lightmap or aesthetic acceptance.']}


def main():
    if not MODEL.is_file():
        print('Model missing; audit not executed: '+str(MODEL),file=sys.stderr); return 2
    try: report=audit(MODEL)
    except Exception as exc:
        report={'schema':1,'model':str(MODEL),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'passed':False,'fatal':f'{type(exc).__name__}: {exc}'}
    REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'report':str(REPORT),'sha256':report.get('sha256')},ensure_ascii=False))
    return 0 if report['passed'] else 1

if __name__=='__main__': sys.exit(main())
