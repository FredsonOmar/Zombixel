"""Produce an original static door insert in this asset's staging only."""
import argparse, hashlib, json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
STAGING = ROOT / 'output/timber-closed-door-insert/staging'
ASSET = 'timber_closed_door_insert'
OWNER = 'fuel-market-urban-industrial-follow-on'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def guard(expected=None):
    c = json.loads((ROOT/'ferramentas/timber_closed_door_insert/ownership.json').read_text(encoding='utf8'))
    p = json.loads((ROOT/'ferramentas/timber_closed_door_insert/production.json').read_text(encoding='utf8'))
    if c.get('asset_id') != ASSET or c.get('owner') != OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid ownership')
    if p.get('asset_id') != ASSET or p.get('owner') != OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid production')
    state=(c['asset_id'],c['owner'],c['token'],c['status'],p['status'])
    if expected is not None and state != expected: raise RuntimeError('Ownership changed')
    return state

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent != stage or out.suffix != '.glb': raise ValueError('Output must be a GLB directly in own staging')
    meta,checkpoint=out.with_suffix('.build.json'),out.with_suffix('.checkpoint.json')
    if any(p.exists() for p in (out,meta,checkpoint)): raise FileExistsError('Output or sidecar exists')
    state=guard()
    records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    rec=next(a for a in records['assets'] if a['asset_id']=='wood_planks')
    if rec['license']!='CC0-1.0': raise ValueError('Unexpected license')
    sources=[]
    for role in ('diffuse','normal_opengl','roughness'):
        item=rec['maps'][role]; path=(ROOT/item['path']).resolve()
        if not path.is_relative_to(ROOT) or records['factory_texture_roles'].get(item['path'])!=role or digest(path)!=item['sha256']: raise ValueError('Source path, role or hash mismatch')
        sources.append(dict(path=item['path'],sha256=item['sha256'],role=role,license=rec['license'],license_url=rec['license_url'],source_url=item['url']))
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    wood=bpy.data.materials.new('Timber PBR'); wood.use_nodes=True
    nodes=wood.node_tree.nodes; links=wood.node_tree.links; bs=nodes.get('Principled BSDF')
    for source in sources:
        tex=nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(ROOT/source['path']),check_existing=True)
        tex.image.colorspace_settings.name='sRGB' if source['role']=='diffuse' else 'Non-Color'
        if source['role']=='diffuse': links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        elif source['role']=='roughness': links.new(tex.outputs['Color'],bs.inputs['Roughness'])
        else:
            normal=nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.45
            links.new(tex.outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    frame=bpy.data.materials.new('Dark painted frame analytical'); frame.use_nodes=True
    bs=frame.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.055,.063,.06,1); bs.inputs['Metallic'].default_value=.08; bs.inputs['Roughness'].default_value=.65
    metal=bpy.data.materials.new('Dark metal grip analytical'); metal.use_nodes=True
    bs=metal.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.045,.05,.055,1); bs.inputs['Metallic'].default_value=.8; bs.inputs['Roughness'].default_value=.4
    def box(name,lo,hi,material):
        x0,y0,z0=lo; x1,y1,z1=hi
        verts=[(x,y,z) for x in (x0,x1) for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))]
        faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(material)
        bpy.context.view_layer.objects.active=obj; obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        uv=mesh.uv_layers.new(name='UVMap'); direction=Vector((0,0,1))
        for face in mesh.polygons:
            n=face.normal.normalized(); u=direction-n*direction.dot(n)
            if u.length<1e-6:
                axis=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda a:abs(a.dot(n))); u=axis-n*axis.dot(n)
            u.normalize(); v=n.cross(u).normalized()
            points=[mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]
            us=[p.dot(u) for p in points]; vs=[p.dot(v) for p in points]; du=max(us)-min(us); dv=max(vs)-min(vs)
            if min(du,dv)<1e-9: raise ValueError('Degenerate UV')
            for i in face.loop_indices:
                p=mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv=(.12+.76*(p.dot(u)-min(us))/du,.68+.04*(p.dot(v)-min(vs))/dv)
        mod=obj.modifiers.new('Triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); obj.select_set(False)
    box('jamb_left',(-.60,-.06,0),(-.45,.06,2.12),frame)
    box('jamb_right',(.45,-.06,0),(.60,.06,2.12),frame)
    box('header',(-.60,-.06,2.12),(.60,.06,2.24),frame)
    box('leaf',(-.51,-.10,.03),(.51,-.06,2.10),wood)
    box('panel_lower',(-.39,-.12,.22),(.39,-.10,.88),wood)
    box('panel_upper',(-.39,-.12,1.18),(.39,-.10,1.96),wood)
    box('pad_lower',(.42,-.12,.98),(.48,-.10,1.04),metal)
    box('pad_upper',(.42,-.12,1.12),(.48,-.10,1.18),metal)
    box('standoff_lower',(.435,-.18,.995),(.465,-.12,1.025),metal)
    box('standoff_upper',(.435,-.18,1.135),(.465,-.12,1.165),metal)
    box('grip_bar',(.435,-.21,.995),(.465,-.18,1.165),metal)
    guard(state); stage.mkdir(parents=True,exist_ok=True)
    if any(p.exists() for p in (out,meta,checkpoint)): raise FileExistsError('Output or sidecar appeared during build')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    guard(state)
    raw=out.read_bytes(); length,kind=struct.unpack_from('<II',raw,12); doc=json.loads(raw[20:20+length]); prim=[p for m in doc['meshes'] for p in m['primitives']]
    data={'asset_id':ASSET,'status':'raw_checkpoint_not_approved','sha256':digest(out),'builder_sha256':digest(Path(__file__)),'method':'Original locally scripted Mixar/bpy; no external generation', 'sources':sources,
          'exported_meshes':len(doc['meshes']),'exported_triangles':sum(doc['accessors'][p['indices']]['count']//3 for p in prim),'materials_exported':[m.get('name') for m in doc.get('materials',[])], 'images_exported':len(doc.get('images',[])), 'tangent_attribute_primitives':sum('TANGENT' in p['attributes'] for p in prim),
          'material_roles':{'Timber PBR':'diffuse, OpenGL normal, roughness','Dark painted frame analytical':'scalar base color, metallic .08, roughness .65','Dark metal grip analytical':'scalar base color, metallic .8, roughness .4'},'bounds_authoring_m': {'min':[-.6,-.21,0], 'max':[.6,.06,2.24], 'note':'nominal authoring dimensions; not a measured export AABB'}, 'uv':'Face-local grain U .12-.88 V .68-.72 in author space; exporter flips V',
          'limitations':['Raw only; independent resource, tangent and geometry audits required','No render, human approval, Godot import or runtime integration','Overlay visual insert only; no collision, physics, gameplay, load or safety certification']}
    for path in (meta,checkpoint):
        guard(state)
        with path.open('x',encoding='utf8') as f: json.dump(data,f,indent=2); f.write('\n')
    guard(state); print('Raw checkpoint:',out,'sha256:',data['sha256'],'triangles:',data['exported_triangles'])
if __name__=='__main__': main()
