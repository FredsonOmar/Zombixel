"""Build one original portable-container raw checkpoint. Safe to import."""
import argparse, hashlib, json, math, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = ROOT / 'output/portable-fuel-container/staging'
ASSET = 'portable_fuel_container'
OWNER = 'fuel-market-urban-industrial-follow-on'

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def stem_evidence_exists(out):
    prefix = (out.stem + '.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))

def guard(expected=None):
    cp = ROOT/'ferramentas/portable_fuel_container/ownership.json'
    pp = ROOT/'ferramentas/portable_fuel_container/production.json'
    c = json.loads(cp.read_text(encoding='utf8')); p = json.loads(pp.read_text(encoding='utf8'))
    if c.get('asset_id') != ASSET or c.get('owner') != OWNER or not c.get('token') or c.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending'):
        raise RuntimeError('Invalid ownership')
    if p.get('asset_id') != ASSET or p.get('owner') != OWNER or p.get('status') not in ('claimed_production_pending', 'visual_resource_delivered_human_engine_integration_pending'):
        raise RuntimeError('Invalid production')
    state = (c['token'], digest(cp), digest(pp))
    if expected is not None and state != expected: raise RuntimeError('Ownership or production changed')
    return state

def inspect(out):
    raw = out.read_bytes(); length, kind = struct.unpack_from('<II',raw,12)
    if raw[:4] != b'glTF' or kind != 0x4e4f534a or struct.unpack_from('<I',raw,8)[0] != len(raw): raise ValueError('Invalid GLB')
    doc = json.loads(raw[20:20+length]); pos = 20+length
    binlen, bintype = struct.unpack_from('<II',raw,pos); blob = raw[pos+8:pos+8+binlen]
    if bintype != 0x004e4942: raise ValueError('Missing BIN')
    def values(index):
        a=doc['accessors'][index]; v=doc['bufferViews'][a['bufferView']]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; typ={5121:'B',5123:'H',5125:'I',5126:'f'}[a['componentType']]; size=struct.calcsize('<'+typ*n); stride=v.get('byteStride',size); start=v.get('byteOffset',0)+a.get('byteOffset',0)
        return [struct.unpack_from('<'+typ*n,blob,start+i*stride) for i in range(a['count'])]
    def sub(a,b): return tuple(x-y for x,y in zip(a,b))
    def dot(a,b): return sum(x*y for x,y in zip(a,b))
    def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    def norm(a): return math.sqrt(dot(a,a))
    prim=[(m,p) for m in doc['meshes'] for p in m['primitives']]
    tangent={'triangles_examined':0,'uv_degenerate_triangles':0,'bad_length_or_orthogonality_corners':0,'bad_tangent_direction_corners':0,'bad_handedness_corners':0,'missing_attribute_primitives':0,'max_normal_length_error':0.0,'max_tangent_length_error':0.0,'max_abs_normal_dot_tangent':0.0}
    for m,p in prim:
        at=p['attributes']
        if not all(x in at for x in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')): tangent['missing_attribute_primitives']+=1; continue
        P,N,T,U=[values(at[x]) for x in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]; ids=[v[0] for v in values(p['indices'])]
        for j in range(0,len(ids),3):
            a,b,c=ids[j:j+3]; e1=sub(P[b],P[a]); e2=sub(P[c],P[a]); d1=sub(U[b],U[a]); d2=sub(U[c],U[a]); det=d1[0]*d2[1]-d1[1]*d2[0]; tangent['triangles_examined']+=1
            if abs(det)<1e-12: tangent['uv_degenerate_triangles']+=1; continue
            td=tuple((e1[k]*d2[1]-e2[k]*d1[1])/det for k in range(3)); bd=tuple((e2[k]*d1[0]-e1[k]*d2[0])/det for k in range(3))
            for i in (a,b,c):
                n=N[i]; t=T[i][:3]; nl=norm(n); tl=norm(t); ndt=dot(n,t); tangent['max_normal_length_error']=max(tangent['max_normal_length_error'],abs(nl-1)); tangent['max_tangent_length_error']=max(tangent['max_tangent_length_error'],abs(tl-1)); tangent['max_abs_normal_dot_tangent']=max(tangent['max_abs_normal_dot_tangent'],abs(ndt))
                if not all(math.isfinite(x) for x in (*n,*t,T[i][3])) or abs(nl-1)>1e-4 or abs(tl-1)>1e-4 or abs(ndt)>1e-4: tangent['bad_length_or_orthogonality_corners']+=1
                projection=tuple(td[k]-n[k]*dot(n,td) for k in range(3)); pl=norm(projection)
                if pl<1e-12 or tl<1e-12 or dot(projection,t)/(pl*tl)<.999: tangent['bad_tangent_direction_corners']+=1
                if dot(cross(n,t),bd)*T[i][3]<=0: tangent['bad_handedness_corners']+=1
    return {'sha256':digest(out),'meshes':len(doc.get('meshes',[])),'mesh_names':[m.get('name') for m in doc.get('meshes',[])],'primitives':len(prim),'triangles':sum(doc['accessors'][p['indices']]['count']//3 for _,p in prim),'position_accessor_bounds_gltf_local':[{'mesh':m.get('name'),'min':doc['accessors'][p['attributes']['POSITION']].get('min'),'max':doc['accessors'][p['attributes']['POSITION']].get('max')} for m,p in prim], 'materials':doc.get('materials',[]),'images':len(doc.get('images',[])),'textures':len(doc.get('textures',[])),'buffers':doc.get('buffers',[]),'tangent_audit':tangent}

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent != stage or out.suffix != '.glb': raise ValueError('Output must be GLB directly in own staging')
    if stem_evidence_exists(out): raise FileExistsError('Output or same-stem dotfile exists')
    state=guard()
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def material(name,color,metal,rough):
        m=bpy.data.materials.new(name); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=color; bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough; return m
    teal=material('Subdued teal analytical',(.13,.22,.22,1),0,.62); dark=material('Dark closure analytical',(.08,.08,.075,1),.25,.5)
    def prism(name,foot,z0,z1,mat):
        n=len(foot); verts=[(x,y,z) for z in (z0,z1) for x,y in foot]; faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mat)
        uv=mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            normal=face.normal.normalized(); axis=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda a:abs(a.dot(normal))); u=(axis-normal*axis.dot(normal)).normalized(); v=normal.cross(u).normalized(); pts=[mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]; us=[p.dot(u) for p in pts]; vs=[p.dot(v) for p in pts]; du=max(us)-min(us); dv=max(vs)-min(vs)
            if min(du,dv)<1e-9: raise ValueError('Degenerate face UV')
            for i in face.loop_indices:
                p=mesh.vertices[mesh.loops[i].vertex_index].co; uv.data[i].uv=((p.dot(u)-min(us))/du,(p.dot(v)-min(vs))/dv)
        bpy.context.view_layer.objects.active=obj; obj.select_set(True); mod=obj.modifiers.new('Triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); obj.select_set(False)
    def box(name,x0,x1,y0,y1,z0,z1): prism(name,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,teal)
    prism('body',[(-.135,-.11),(.135,-.11),(.16,-.085),(.16,.085),(.135,.11),(-.135,.11),(-.16,.085),(-.16,-.085)],0,.42,teal)
    box('handle_left',-.0825,-.0575,-.018,.018,.42,.49); box('handle_right',.0575,.0825,-.018,.018,.42,.49); box('handle_bridge',-.0825,.0825,-.018,.018,.49,.515)
    for name,r,z0,z1 in [('neck',.035,.42,.445),('lid',.039,.445,.465)]:
        prism(name,[(.10+r*math.cos(2*math.pi*i/32),-.065+r*math.sin(2*math.pi*i/32)) for i in range(32)],z0,z1,dark)
    guard(state); stage.mkdir(parents=True,exist_ok=True)
    if stem_evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state); bpy.ops.object.select_all(action='SELECT')
    result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if 'FINISHED' not in result: raise RuntimeError('Export failed')
    guard(state); report=inspect(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local scripted Mixar/bpy geometry, no external service, prior GLB or image sources','source_images':[],'artist_coordinates':'Z up; dimensions artistic and revisable, not capacity','limitations':['No independent geometry acceptance or visual review','No Godot, runtime integration, collision, physics, navigation, gameplay or animation','No engineering, storage, fire, load or safety certification']})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state); print('RAW',out,'SHA256',report['sha256'],'triangles',report['triangles'],'tangents',report['tangent_audit'])

if __name__ == '__main__': main()
