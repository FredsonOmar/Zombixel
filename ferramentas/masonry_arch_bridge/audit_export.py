"""Independent GLB audit. Python CLI emits JSON; legacy Mixar route retained."""
import sys, os, json, struct, math, hashlib, traceback
from pathlib import Path

try:
    import bpy
except ModuleNotFoundError:
    # Offline acceptance uses the established strict resource/tangent auditor,
    # without starting the rendering application or changing other assets.
    import geometry_common as common
    candidate=Path(sys.argv[1]) if len(sys.argv)>1 else common.DEFAULT
    validator=common.load('arch_bridge_strict_audit',common.ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    result=validator.audit(candidate)
    result['sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest()
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['passed'] else 1)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'output/masonry-arch-bridge/staging/final-b.glb'
path = Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv and len(sys.argv)>sys.argv.index('--')+1 else DEFAULT
errors=[]; notes=[]
def check(ok, msg):
    if not ok: errors.append(msg)
try:
    data=path.read_bytes(); check(len(data)>=20, 'truncated GLB')
    magic,version,length=struct.unpack_from('<4sII',data); check(magic==b'glTF' and version==2 and length==len(data),'bad GLB header/length')
    chunks=[]; pos=12
    while pos<len(data):
        n,t=struct.unpack_from('<II',data,pos); pos+=8
        if n%4 or pos+n>len(data): raise ValueError('invalid chunk length/alignment')
        chunks.append((t,data[pos:pos+n])); pos+=n
    check(len(chunks)==2 and chunks[0][0]==0x4e4f534a and chunks[1][0]==0x004e4942,'expected JSON and BIN chunks')
    doc=json.loads(chunks[0][1]); binary=chunks[1][1]; buffers=doc.get('buffers',[])
    check(len(buffers)==1 and 'uri' not in buffers[0] and buffers[0]['byteLength']<=len(binary) and len(binary)-buffers[0]['byteLength']<=3,'invalid embedded buffer')
    views=doc.get('bufferViews',[]); accessors=doc.get('accessors',[])
    for i,v in enumerate(views):
        check(v.get('buffer')==0 and v.get('byteOffset',0)>=0 and v.get('byteLength',0)>0 and v.get('byteOffset',0)+v.get('byteLength',0)<=buffers[0]['byteLength'],f'bufferView {i} outside buffer')
    types={5120:('b',1),5121:('B',1),5122:('h',2),5123:('H',2),5125:('I',4),5126:('f',4)}; sizes={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}
    def read_accessor(idx):
        a=accessors[idx]
        if 'sparse' in a or 'bufferView' not in a: raise ValueError(f'accessor {idx}: sparse or missing bufferView unsupported')
        v=views[a['bufferView']]; fmt,sz=types[a['componentType']]; count=a['count']; width=sizes[a['type']]; stride=v.get('byteStride',sz*width); off=a.get('byteOffset',0)
        if count<=0 or off<0 or stride<sz*width or off+(count-1)*stride+sz*width>v['byteLength']: raise ValueError(f'accessor {idx}: invalid bounds')
        base=v.get('byteOffset',0)+off
        return [struct.unpack_from('<'+fmt*width,binary,base+j*stride) for j in range(count)]
    for i in range(len(accessors)): read_accessor(i)
    primitives=0; triangles=0
    for mi,mesh in enumerate(doc.get('meshes',[])):
      for pi,p in enumerate(mesh.get('primitives',[])):
        primitives+=1; label=f'mesh {mi} primitive {pi}'; attrs=p['attributes']; check(p.get('mode',4)==4,label+' not triangles')
        for key in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'): check(key in attrs,label+' missing '+key)
        if not all(k in attrs for k in ('POSITION','NORMAL','TEXCOORD_0','TANGENT')): continue
        P,N,U,T=[read_accessor(attrs[k]) for k in ('POSITION','NORMAL','TEXCOORD_0','TANGENT')]
        check(len(P)==len(N)==len(U)==len(T),label+' attribute count mismatch')
        idx=[x[0] for x in read_accessor(p['indices'])] if 'indices' in p else list(range(len(P)))
        check(len(idx)%3==0 and all(isinstance(i,int) and 0<=i<len(P) for i in idx),label+' invalid indices')
        if len(idx)%3 or any(i<0 or i>=len(P) for i in idx): continue
        for j,(n,t,u) in enumerate(zip(N,T,U)):
            if not all(math.isfinite(x) for x in (*n,*t,*u,*P[j])) or abs(sum(x*x for x in n)-1)>0.03 or abs(sum(x*x for x in t[:3])-1)>0.03 or abs(sum(n[k]*t[k] for k in range(3)))>0.03 or abs(abs(t[3])-1)>0.01:
                errors.append(label+f' invalid normal/tangent/UV at vertex {j}'); break
        badgeo=baduv=badtan=0
        for a,b,c in zip(idx[::3],idx[1::3],idx[2::3]):
            triangles+=1; e1=[P[b][k]-P[a][k] for k in range(3)]; e2=[P[c][k]-P[a][k] for k in range(3)]
            cross=lambda x,y:(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0])
            if sum(x*x for x in cross(e1,e2))<1e-18: badgeo+=1; continue
            du1,dv1=U[b][0]-U[a][0],U[b][1]-U[a][1]; du2,dv2=U[c][0]-U[a][0],U[c][1]-U[a][1]; det=du1*dv2-du2*dv1
            if abs(det)<1e-12: baduv+=1; continue
            tangent=[(e1[k]*dv2-e2[k]*dv1)/det for k in range(3)]; bitan=[(e2[k]*du1-e1[k]*du2)/det for k in range(3)]
            for v in (a,b,c):
                n=N[v]; t=T[v]; nd=sum(tangent[k]*n[k] for k in range(3)); proj=[tangent[k]-nd*n[k] for k in range(3)]; mag=math.sqrt(sum(x*x for x in proj))
                if mag>1e-12 and (sum(proj[k]*t[k] for k in range(3))/mag<0.5 or sum(cross(n,t[:3])[k]*bitan[k] for k in range(3))*t[3]<=0): badtan+=1
        check(not badgeo,label+f' {badgeo} degenerate geometry triangles'); check(not baduv,label+f' {baduv} degenerate UV triangles'); check(not badtan,label+f' {badtan} inconsistent tangent corners')
    check(primitives>0 and triangles>0,'no triangles')
    images=doc.get('images',[])
    for i,img in enumerate(images):
        check('bufferView' in img and img.get('mimeType') in ('image/png','image/jpeg'),f'image {i} not embedded PNG/JPEG')
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(path))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; check(bool(meshes),'bpy imported no meshes')
    for im in bpy.data.images:
        if im.source=='FILE':
            if im.size[0]*im.size[1]==0: errors.append('image decode failed: '+im.name)
            else:
                try:
                    if not len(im.pixels): errors.append('image pixels missing: '+im.name)
                    else: _=im.pixels[0]
                except Exception as exc: errors.append('image decode failed: '+im.name+': '+str(exc))
    notes.append(f'primitives={primitives} triangles={triangles} images={len(images)} imported_mesh_objects={len(meshes)}')
    notes.append('Embedded image metadata and imported image decode only; unused image payloads and visual/PBR or engine acceptance not certified.')
    digest=hashlib.sha256(data).hexdigest()
except Exception as e:
    errors.append(f'{type(e).__name__}: {e}'); traceback.print_exc(); digest=None
result={'asset':str(path),'sha256':digest,'status':'FAIL' if errors else 'PASS','errors':errors,'notes':notes}
print('AUDIT_RESULT '+json.dumps(result,ensure_ascii=False)); sys.stdout.flush()
if errors: raise SystemExit(1)
