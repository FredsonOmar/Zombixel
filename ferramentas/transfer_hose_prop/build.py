"""Create one raw hose checkpoint locally. Importing this module has no side effects."""
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'ferramentas/transfer_hose_prop'
STAGING = ROOT / 'output/transfer-hose-prop/staging'
ASSET = 'transfer_hose_prop'
OWNER = 'fuel-market-urban-industrial-follow-on'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def evidence_exists(out):
    prefix = (out.stem + '.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))

def guard(expected=None):
    cp, pp = HERE/'ownership.json', HERE/'production.json'
    c, p = (json.loads(x.read_text(encoding='utf8')) for x in (cp, pp))
    if c.get('asset_id') != ASSET or c.get('owner') != OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
        raise RuntimeError('Invalid ownership')
    if p.get('asset_id') != ASSET or p.get('owner') != OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending') or p.get('claim') != 'ferramentas/transfer_hose_prop/ownership.json' or p.get('scope') != c.get('scope'):
        raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file():
        raise RuntimeError('STOP marker missing')
    state = (c['token'], digest(cp), digest(pp))
    if expected is not None and state != expected:
        raise RuntimeError('Ownership or production changed')
    return state

def normals_audit(out):
    raw = out.read_bytes(); n, typ = struct.unpack_from('<II', raw, 12)
    if raw[:4] != b'glTF' or typ != 0x4e4f534a: raise ValueError('Invalid GLB')
    doc = json.loads(raw[20:20+n]); off = 20+n
    length, kind = struct.unpack_from('<II',raw,off)
    if kind != 0x004e4942: raise ValueError('Missing binary chunk')
    blob = raw[off+8:off+8+length]
    def values(idx):
        a=doc['accessors'][idx]; v=doc['bufferViews'][a['bufferView']]
        count={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; t={5121:'B',5123:'H',5125:'I',5126:'f'}[a['componentType']]
        size=struct.calcsize('<'+t*count); stride=v.get('byteStride',size); start=v.get('byteOffset',0)+a.get('byteOffset',0)
        return [struct.unpack_from('<'+t*count,blob,start+i*stride) for i in range(a['count'])]
    checked=bad=deg=0; max_length_error=0.0; min_dot=1.0; uv_degenerate=0
    for mesh in doc.get('meshes',[]):
        for p in mesh['primitives']:
            at=p['attributes']; P,N,U=(values(at[x]) for x in ('POSITION','NORMAL','TEXCOORD_0')); ids=[x[0] for x in values(p['indices'])]
            for k in range(0,len(ids),3):
                a,b,c=ids[k:k+3]; e=[P[b][i]-P[a][i] for i in range(3)]; f=[P[c][i]-P[a][i] for i in range(3)]
                cross=(e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]); cl=math.sqrt(sum(x*x for x in cross))
                d1=[U[b][i]-U[a][i] for i in range(2)]; d2=[U[c][i]-U[a][i] for i in range(2)]
                if abs(d1[0]*d2[1]-d1[1]*d2[0])<1e-12: uv_degenerate+=1
                if cl<1e-12: deg+=1; continue
                for i in (a,b,c):
                    normal=N[i]; nl=math.sqrt(sum(x*x for x in normal)); checked+=1
                    if not all(math.isfinite(x) for x in normal) or not math.isfinite(nl) or nl<1e-12: bad+=1; continue
                    error=abs(nl-1); dp=sum(cross[j]*normal[j] for j in range(3))/(cl*nl); min_dot=min(min_dot,dp); max_length_error=max(max_length_error,error)
                    if error>1e-4 or dp<.999: bad+=1
    return {'corners_checked':checked,'bad_normal_corners':bad,'degenerate_geometry_triangles':deg,'uv_degenerate_triangles':uv_degenerate,'minimum_normal_face_dot':min_dot,'maximum_normal_length_error':max_length_error,'space':'glTF mesh local; authored object identity, flat faces','tangent_attribute_primitives':sum('TANGENT' in p['attributes'] for m in doc.get('meshes',[]) for p in m['primitives'])}

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent != stage or out.suffix != '.glb': raise ValueError('Output must be GLB directly in own staging')
    if evidence_exists(out): raise FileExistsError('Output or same-stem dotfile exists')
    state=guard()
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    centers=[(.20,-.40,.012)]+[(.20*math.cos(math.pi*i/48),.20*math.sin(math.pi*i/48),.012) for i in range(49)]+[(-.20,-.40,.012)]
    tangents=[(0,1,0)]+[(-math.sin(math.pi*i/48),math.cos(math.pi*i/48),0) for i in range(49)]+[(0,-1,0)]
    verts=[]
    for radius in (.012,.008):
        for center,t in zip(centers,tangents):
            n=(t[1],-t[0],0)
            for j in range(16):
                phi=2*math.pi*j/16
                verts.append(tuple(center[k]+radius*((math.cos(phi) if k==2 else 0)+math.sin(phi)*n[k]) for k in range(3)))
    faces=[]; layer=51*16
    for i in range(50):
        for j in range(16):
            a=i*16+j; b=i*16+(j+1)%16; c=(i+1)*16+(j+1)%16; d=(i+1)*16+j
            faces.extend(((a,b,c),(a,c,d),(layer+a,layer+c,layer+b),(layer+a,layer+d,layer+c)))
    for end in (0,50):
        for j in range(16):
            a=end*16+j; b=end*16+(j+1)%16; ia=layer+a; ib=layer+b
            faces.extend(((a,ia,ib),(a,ib,b)) if end==0 else ((a,ib,ia),(a,b,ib)))
    mesh=bpy.data.meshes.new('Hollow annular tube'); mesh.from_pydata(verts,[],faces); mesh.update()
    obj=bpy.data.objects.new('Loose U-shaped hollow tube',mesh); bpy.context.collection.objects.link(obj)
    mat=bpy.data.materials.new('Dark rubber analytic'); mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.035,.043,.040,1); bs.inputs['Metallic'].default_value=0; bs.inputs['Roughness'].default_value=.78
    mesh.materials.append(mat); uv=mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        pts=[mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]
        u=(pts[1]-pts[0]).normalized(); v=face.normal.cross(u).normalized()
        for li,p in zip(face.loop_indices,pts): uv.data[li].uv=((p-pts[0]).dot(u),(p-pts[0]).dot(v))
    guard(state); stage.mkdir(parents=True,exist_ok=True)
    if evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state); bpy.context.view_layer.objects.active=obj; obj.select_set(True)
    result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if 'FINISHED' not in result: raise RuntimeError('Export failed')
    guard(state)
    spec=importlib.util.spec_from_file_location('portable_inspector',ROOT/'ferramentas/portable_fuel_container/build.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    report=module.inspect(out); report['normal_uv_audit']=normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local scripted Mixar/bpy geometry; no external service, prior GLB or image sources','source_images':[],'authored_coordinates':'Z-up; artistic bounds and radii are revisable; glTF export Y-up','construction':{'rings':len(centers),'cross_section_sides':16,'outer_radius':.012,'inner_radius':.008,'source_vertices':len(verts),'source_triangles':len(faces),'faceted':True,'lumen':'open at both annular end rings; independent proof pending'},'process_log':['Guard and same-stem check passed before construction','Exclusive output reservation before export','Mixar bpy export returned '+str(sorted(result)),'Ownership and production unchanged after export','GLB parsed for counts/material/bounds and local normal/UV audit'], 'limitations':['Raw checkpoint only: no independent geometry validation or visual review','No render, Godot, integration, collision, physics, navigation, gameplay or animation','No fuel compatibility, pressure, flow, fire, load, engineering or safety certification']})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state); print('RAW',out,'SHA256',report['sha256'],'triangles',report['triangles'],'normal_uv',report['normal_uv_audit'])

if __name__ == '__main__': main()
