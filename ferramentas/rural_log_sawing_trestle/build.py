"""Original local sawbuck raw builder; Mixar -b -P build.py -- --output <staging/name.glb>."""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = (ROOT / 'output/rural-log-sawing-trestle/staging').resolve()
ASSET = 'rural_log_sawing_trestle'
OWNER = 'fuel-market-urban-industrial-follow-on'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def guard(expected=None):
    claim = json.loads((ROOT / 'ferramentas/rural_log_sawing_trestle/ownership.json').read_text(encoding='utf8'))
    prod = json.loads((ROOT / 'ferramentas/rural_log_sawing_trestle/production.json').read_text(encoding='utf8'))
    if claim.get('asset_id') != ASSET or claim.get('owner') != OWNER or not claim.get('token') or claim.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
        raise RuntimeError('Invalid ownership')
    if prod.get('asset_id') != ASSET or prod.get('owner') != OWNER or prod.get('status') not in ('claimed_production_pending','reserved','visual_resource_delivered_human_engine_integration_pending'):
        raise RuntimeError('Invalid production status')
    identity = (claim['asset_id'], claim['owner'], claim['token'], claim['status'], prod['status'])
    if expected is not None and expected != identity:
        raise RuntimeError('Ownership changed')
    return identity

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out = Path(args.output).resolve()
    if out.parent != STAGING or out.suffix != '.glb':
        raise ValueError('Output must be a GLB directly in asset staging')
    meta, checkpoint = out.with_suffix('.build.json'), out.with_suffix('.checkpoint.json')
    if any(p.exists() for p in (out, meta, checkpoint)):
        raise FileExistsError('Refusing to overwrite checkpoint or sidecar')
    identity = guard()
    records = json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    rec = next(a for a in records['assets'] if a['asset_id'] == 'wood_planks')
    if rec['license'] != 'CC0-1.0':
        raise ValueError('Unexpected license')
    sources = []
    for role in ('diffuse', 'normal_opengl', 'roughness'):
        item = rec['maps'][role]
        path = (ROOT/item['path']).resolve()
        if not path.is_relative_to(ROOT) or records['factory_texture_roles'].get(item['path']) != role or sha(path) != item['sha256']:
            raise ValueError('Source path, role or hash mismatch')
        sources.append({'path':item['path'], 'sha256':item['sha256'], 'role':role, 'license':rec['license'], 'license_url':rec['license_url'], 'source_url':item['url']})
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    wood = bpy.data.materials.new('Timber PBR'); wood.use_nodes = True
    nodes = wood.node_tree.nodes; links = wood.node_tree.links; bs = nodes.get('Principled BSDF')
    for item in sources:
        tex = nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(ROOT/item['path']), check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if item['role'] == 'diffuse' else 'Non-Color'
        if item['role'] == 'diffuse': links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        elif item['role'] == 'roughness': links.new(tex.outputs['Color'], bs.inputs['Roughness'])
        else:
            normal = nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value = .45
            links.new(tex.outputs['Color'], normal.inputs['Color']); links.new(normal.outputs['Normal'], bs.inputs['Normal'])
    objects=[]
    def mesh_obj(name, verts, faces, mat, direction):
        mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mat)
        bpy.context.view_layer.objects.active=obj; obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        uv=mesh.uv_layers.new(name='UVMap'); direction=Vector(direction)
        for poly in mesh.polygons:
            n=poly.normal.normalized(); grain=direction-n*direction.dot(n)
            if grain.length < 1e-6:
                axis=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda a:abs(a.dot(n)))
                grain=axis-n*axis.dot(n)
            grain.normalize(); across=n.cross(grain).normalized()
            pts=[mesh.vertices[mesh.loops[i].vertex_index].co for i in poly.loop_indices]
            us=[p.dot(grain) for p in pts]; vs=[p.dot(across) for p in pts]
            u0=min(us); du=max(us)-u0; v0=min(vs); dv=max(vs)-v0
            if min(du,dv)<1e-9: raise ValueError('Degenerate UV projection')
            for i in poly.loop_indices:
                p=mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv=(.12+.76*(p.dot(grain)-u0)/du,.68+.04*(p.dot(across)-v0)/dv)
        tri=obj.modifiers.new('triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
        obj.select_set(False); objects.append(obj)
    def box(name,x0,x1,y0,y1,z0,z1,mat,direction):
        verts=[(x,y,z) for x in (x0,x1) for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))]
        faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        mesh_obj(name,verts,faces,mat,direction)
    # X frames in yz planes, timber lengths end in horizontal cuts.
    # The broad x-facing surfaces coincide at each crossover (not interpenetrating).
    for side, spans in [('Left',[(-.75,-.65),(-.65,-.55)]), ('Right',[(.65,.75),(.55,.65)])]:
        for index,(x0,x1) in enumerate(spans):
            sign=1 if index == 0 else -1
            bottom=-.30*sign; top=.30*sign; w=.055
            yz=[(bottom-w,0),(bottom+w,0),(top+w,1.05),(top-w,1.05)]
            verts=[(x,y,z) for x in (x0,x1) for y,z in yz]
            faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
            mesh_obj('Leg_'+side+'_'+str(index+1),verts,faces,wood,(0,.60*sign,1.05))
    # Rails end against the inner x-faces of their respective leg layers.
    # The y extent sits within the leg cross section throughout the rail height.
    for index,(x0,x1) in enumerate([(-.65,.65),(-.55,.55)]):
        sign=1 if index==0 else -1
        center=sign*(-.30+.60*.30/1.05)
        box('Longitudinal_tie_'+str(index+1),x0,x1,center-.020,center+.020,.27,.33,wood,(1,0,0))
    guard(identity); STAGING.mkdir(parents=True,exist_ok=True)
    if any(p.exists() for p in (out,meta,checkpoint)): raise FileExistsError('Checkpoint appeared during build')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    guard(identity)
    raw=out.read_bytes(); length,kind=struct.unpack_from('<II',raw,12); doc=json.loads(raw[20:20+length])
    primitives=[p for m in doc['meshes'] for p in m['primitives']]
    triangles=sum(doc['accessors'][p['indices']]['count']//3 for p in primitives)
    pts=[o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    bounds=[[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
    data={'asset_id':ASSET,'status':'raw_checkpoint_not_approved','sha256':sha(out),'builder_sha256':sha(Path(__file__)),
          'method':'Original local scripted Mixar/bpy, no external generation','sources':sources,
          'bounds_blender_xyz_m':bounds,'dimensions_blender_xyz_m':[bounds[1][i]-bounds[0][i] for i in range(3)],
          'exported_accessors':len(doc.get('accessors',[])),'exported_meshes':len(doc['meshes']),'exported_triangles':triangles,'materials_exported':len(doc.get('materials',[])),
          'images_exported':len(doc.get('images',[])),'tangent_attribute_primitives':sum('TANGENT' in p['attributes'] for p in primitives),
          'uv':'Face-local grain basis assigned before triangulation; U .12-.88 V .68-.72; endcaps use fallback basis',
          'limitations':['Raw only; independent geometry/contact and tangent audits required','No render, human approval, Godot import or runtime integration','Static decorative structure; no physics, collision, functionality or engineering certification']}
    with meta.open('x',encoding='utf8') as f: json.dump(data,f,indent=2); f.write('\n')
    guard(identity)
    with checkpoint.open('x',encoding='utf8') as f: json.dump(data,f,indent=2); f.write('\n')
    guard(identity)
    print('Raw checkpoint:',out,'sha256:',data['sha256'],'triangles:',triangles)

if __name__ == '__main__': main()
