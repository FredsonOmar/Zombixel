"""Validate binary glTF, material images, geometry and matching mouth profiles."""
import json,struct,math,hashlib,io
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2]; A=R/'assets/environment_3d/urban_street_kit'; O=R/'output/urban-street-kit'; O.mkdir(parents=True,exist_ok=True)
reports={}; mouths={}
for name in ('straight','corner','crossroads','alley'):
    folder=A/name; raw=(folder/'model.glb').read_bytes(); meta=json.loads((folder/'metadata.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==meta['sha256']
    magic,version,total=struct.unpack_from('<4sII',raw); assert (magic,version,total)==(b'glTF',2,len(raw))
    length,typ=struct.unpack_from('<I4s',raw,12); assert typ==b'JSON'; gl=json.loads(raw[20:20+length]); pos=20+length
    n,typ=struct.unpack_from('<I4s',raw,pos); assert typ==b'BIN\0' and pos+8+n==len(raw); blob=raw[pos+8:]
    for image in gl['images']:
        v=gl['bufferViews'][image['bufferView']]; payload=blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        im=Image.open(io.BytesIO(payload)); im.load(); assert im.width and im.height
    def accessor(i):
        a=gl['accessors'][i]; v=gl['bufferViews'][a['bufferView']]; fmts={5126:'f',5125:'I',5123:'H',5121:'B'}; dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}; fmt='<'+fmts[a['componentType']]*dims[a['type']]; size=struct.calcsize(fmt); stride=v.get('byteStride',size); off=v.get('byteOffset',0)+a.get('byteOffset',0)
        assert off>=v.get('byteOffset',0) and off+(a['count']-1)*stride+size<=v.get('byteOffset',0)+v['byteLength']<=len(blob)
        return [struct.unpack_from(fmt,blob,off+i*stride) for i in range(a['count'])]
    tris=[]; top_tris=[]; allpos=[]; verts=0; primitives=0; edges={}
    for mesh in gl['meshes']:
        for p in mesh['primitives']:
            primitives+=1; at=p['attributes']; assert all(x in at for x in ('POSITION','NORMAL','TANGENT','TEXCOORD_0'))
            xyz=accessor(at['POSITION']); normal=accessor(at['NORMAL']); tangent=accessor(at['TANGENT']); uv=accessor(at['TEXCOORD_0']); ids=[t[0] for t in accessor(p['indices'])]; verts+=len(xyz); allpos+=xyz
            assert len(xyz)==len(normal)==len(tangent)==len(uv) and len(ids)%3==0
            assert all(math.isfinite(z) for arr in (xyz,normal,tangent,uv) for row in arr for z in row)
            assert all(abs(sum(t*t for t in v)-1)<.002 for v in normal)
            assert all(abs(sum(t*t for t in v[:3])-1)<.002 and abs(abs(v[3])-1)<.001 and abs(sum(v[i]*normal[j][i] for i in range(3)))<.002 for j,v in enumerate(tangent))
            assert max(ids)<len(xyz)
            for k in range(0,len(ids),3):
                a,b,c=[xyz[i] for i in ids[k:k+3]]; u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]; cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]); assert sum(t*t for t in cross)>1e-16
                assert all(sum(cross[i]*normal[j][i] for i in range(3))>0 for j in ids[k:k+3]), 'face normal disagrees with winding'
                tris.append((a,b,c))
                if cross[1]>1e-10: top_tris.append((a,b,c))
                points=[tuple(round(x,6) for x in p) for p in (a,b,c)]
                for p,q in zip(points,points[1:]+points[:1]):
                    key=tuple(sorted((p,q)));edges[key]=edges.get(key,0)+1
    assert all(count==2 for count in edges.values()), (name,'open/nonmanifold exported solid')
    assert len(tris)==meta['triangles'] and len(gl['meshes'])==meta['meshes']
    assert len(gl['materials'])==3
    # glTF Y up: probe horizontal coordinates x,z against all projected triangles.
    def heights(x,z):
        found=[]
        for a,b,c in top_tris:
            den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
            if abs(den)<1e-12: continue
            u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
            v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den; w=1-u-v
            if min(u,v,w)>-1e-6: found.append(u*a[1]+v*b[1]+w*c[1])
        return sorted(set(round(t,5) for t in found))
    # z = -source Y, rotation converts source X,Y,Z to glTF X,Z,-Y
    samples=[-4.9,-4,-3.1,-2.9,0,2.9,3.1,4,4.9]
    edges={'east':[heights(4.9999,s) for s in samples], 'west':[heights(-4.9999,s) for s in samples], 'north':[heights(s,-4.9999) for s in samples], 'south':[heights(s,4.9999) for s in samples]}
    if name=='corner': selected=['west','south']
    else: selected=['east','west'] if name!='crossroads' else list(edges)
    mouths[name]=[edges[x] for x in selected]
    assert all(len(h)==1 for edge in mouths[name] for h in edge), (name,edges)
    # Sample intersection interior at non-edge points to detect overlapping layers/holes.
    if name=='crossroads':
        for x in (-4.5,-3.1,-2.5,-1.1,.7,2.5,3.1,4.5):
            for z in (-4.5,-3.1,-2.5,-1.1,.7,2.5,3.1,4.5): assert len(heights(x,z))==1,(x,z,heights(x,z))
    if name=='straight':
        assert heights(0,-4)[0]<heights(.3,-4)[0]-.008, 'score joint is not recessed'
        assert abs(heights(0,0)[0]-.08)<1e-6
        straight_at_two=heights(.3,-2)[0]
    if name=='alley':
        assert heights(.3,-2)[0]>straight_at_two+.14, 'alley is not narrowed at its centre'
    bounds=[[min(v[i] for v in allpos),max(v[i] for v in allpos)] for i in range(3)]
    assert bounds[1][0]==0 and abs(bounds[1][1]-.23)<1e-6
    reports[name]={'sha256':meta['sha256'],'vertices_exported':verts,'triangles':len(tris),'primitives':primitives,'images':len(gl['images']),'gltf_bounds':bounds,'closed_manifold':True}
ref=mouths['straight'][0]
for name,edges in mouths.items():
    for edge in edges: assert edge==ref,(name,edge,ref)
for name in reports:
    meta_path=A/name/'metadata.json'; meta=json.loads(meta_path.read_text()); meta['measured']=reports[name]; meta_path.write_text(json.dumps(meta,indent=2),encoding='utf-8'); (A/name/'asset.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    manifest=json.loads((O/'render_manifest.json').read_text())
    assert manifest[name]['model_sha256']==reports[name]['sha256'], 'render belongs to an older model'
    for view in ('top','oblique'):
        im=Image.open(O/(name+'_'+view+'.png')); im.load(); assert im.size==(800,800)
canvas=Image.new('RGB',(1600,920),'#181818'); draw=ImageDraw.Draw(canvas); font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
labels={'straight':'Rua reta','corner':'Curva de 90 graus','crossroads':'Cruzamento','alley':'Beco de serviço — trecho afunilado'}
for idx,name in enumerate(reports):
    for j,view in enumerate(('oblique','top')):
        im=Image.open(O/(name+'_'+view+'.png')).convert('RGB').resize((400,400)); x=(idx%2)*800+j*400; y=(idx//2)*460+60; canvas.paste(im,(x,y))
        if j==0: draw.text((x+12,y-50),labels[name],fill='white',font=font)
canvas.save(O/'prancha.jpg',quality=90)
(O/'validation.json').write_text(json.dumps({'status':'passed','mouths':'sampled equal at 9 positions on each connecting edge','crossroads':'64 sampled top-surface positions, one unique height; underside excluded by outward face winding','closed_solids':4,'joints':'geometric score depression verified','alley':'central narrowing compared against straight','assets':reports},indent=2))
print(json.dumps(reports,indent=2)); print('PASS GLB / PBR / mesh / sampled mouths / sampled intersection / renders')
