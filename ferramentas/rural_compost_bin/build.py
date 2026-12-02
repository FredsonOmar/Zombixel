"""Local raw checkpoint: Mixar -b -P build.py -- --output <staging/raw-a.glb>."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = (ROOT / 'output/rural-compost-bin/staging').resolve()
CLAIM = ROOT / 'ferramentas/rural_compost_bin/ownership.json'
OWNER = 'fuel-market-urban-industrial-follow-on'
ASSET = 'rural_compost_bin'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(expected=None):
    d = json.loads(CLAIM.read_text(encoding='utf8'))
    if (d.get('asset_id') != ASSET or d.get('owner') != OWNER or not d.get('token') or
            d.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Invalid ownership; production refused')
    prod = json.loads((ROOT / 'ferramentas/rural_compost_bin/production.json').read_text(encoding='utf8'))
    if (prod.get('asset_id') != ASSET or prod.get('owner') != OWNER or prod.get('status') not in
            ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Invalid production status')
    identity = (d['asset_id'], d['owner'], d['token'], d['status'], prod['status'])
    if expected is not None and identity != expected:
        raise RuntimeError('Ownership changed during production')
    return identity


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True)
    opts = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out = Path(opts.output).resolve()
    if out.parent != STAGING or out.suffix != '.glb':
        raise ValueError('Only GLB directly within own staging is allowed')
    meta, checkpoint = out.with_suffix('.build.json'), out.with_suffix('.checkpoint.json')
    if any(x.exists() for x in (out, meta, checkpoint)):
        raise FileExistsError('Refusing to overwrite existing checkpoint')
    identity = guard()
    import bpy
    from mathutils import Vector
    records = json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    rec = next(a for a in records['assets'] if a['asset_id'] == 'wood_planks')
    if rec['license'] != 'CC0-1.0':
        raise ValueError('Unexpected timber license')
    sources = []
    for role in ('diffuse', 'normal_opengl', 'roughness'):
        item = rec['maps'][role]; path = ROOT / item['path']; digest = sha(path)
        if digest != item['sha256']:
            raise ValueError('Source hash mismatch: ' + str(path))
        sources.append({'path':item['path'], 'sha256':digest, 'role':role,
                        'license':rec['license'], 'license_url':rec['license_url'],
                        'source_url':item['url'], 'method':'Unmodified Poly Haven source, face-local UV crop'})
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    wood = bpy.data.materials.new('Timber PBR'); wood.use_nodes = True
    n = wood.node_tree.nodes; links = wood.node_tree.links; bs = n.get('Principled BSDF')
    for item in sources:
        tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(ROOT / item['path']), check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if item['role'] == 'diffuse' else 'Non-Color'
        if item['role'] == 'diffuse': links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        elif item['role'] == 'roughness': links.new(tex.outputs['Color'], bs.inputs['Roughness'])
        else:
            normal = n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value = .45
            links.new(tex.outputs['Color'], normal.inputs['Color']); links.new(normal.outputs['Normal'], bs.inputs['Normal'])
    objects = []
    def mesh_obj(name, verts, faces, mat, direction):
        mesh = bpy.data.meshes.new(name); mesh.from_pydata(verts, [], faces); mesh.update()
        obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mat)
        bpy.context.view_layer.objects.active = obj; obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        # Assign UV by original whole face, BEFORE triangulation to share mapping across its triangles.
        uv = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            normal = poly.normal.normalized(); grain = direction - normal * direction.dot(normal)
            if grain.length < 1e-6:
                candidate = min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda v:abs(v.dot(normal)))
                grain = candidate - normal * candidate.dot(normal)
            grain.normalize(); across = normal.cross(grain).normalized()
            points = [mesh.vertices[mesh.loops[i].vertex_index].co for i in poly.loop_indices]
            vals = [pt.dot(across) for pt in points]; mid=(min(vals)+max(vals))/2; width=max(max(vals)-min(vals), 1e-6)
            along=[pt.dot(grain) for pt in points];start=min(along);length=max(max(along)-start,1e-6)
            for i in poly.loop_indices:
                pt=mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (.12 + .76*(pt.dot(grain)-start)/length, .70 + .04*(pt.dot(across)-mid)/width)
        tri = obj.modifiers.new('triangulate', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
        obj.select_set(False); objects.append(obj)
    def box(name,x0,x1,y0,y1,z0,z1,mat,direction):
        verts=[(x,y,z) for x in (x0,x1) for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))]
        faces=[(3,2,1,0),(4,5,6,7)] + [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        mesh_obj(name,verts,faces,mat,Vector(direction))
    # Four 90 mm square posts, all planted at z=0.
    for x in (-.705, .705):
        for y in (-.605, .605):
            box('Post_%s_%s' % (x,y), x-.045,x+.045,y-.045,y+.045,0,1.25,wood,(0,0,1))
    # Rails butt against the inner faces of posts; the front rail is at ground level.
    for y in (-.605,.605):
        box('Base_front_rear_%s' % y,-.66,.66,y-.035,y+.035,0,.07,wood,(1,0,0))
    for x in (-.705,.705):
        box('Base_side_%s' % x,x-.035,x+.035,-.56,.56,0,.07,wood,(0,1,0))
    # Rear and both sides: five 120 mm boards separated by ventilation gaps.
    for j,z in enumerate((.13,.35,.57,.79,1.01)):
        box('Rear_slat_%d' % j,-.66,.66,.57,.64,z,z+.12,wood,(1,0,0))
        for x in (-.705,.705):
            box('Side_slat_%s_%d' % (x,j),x-.035,x+.035,-.56,.56,z,z+.12,wood,(0,1,0))
    # Two low boards; an uninterrupted opening above.
    for j,z in enumerate((.13,.27)):
        box('Front_retainer_%d' % j,-.66,.66,-.64,-.57,z,z+.12,wood,(1,0,0))
    guard(identity); STAGING.mkdir(parents=True,exist_ok=True)
    if any(x.exists() for x in (out,meta,checkpoint)): raise FileExistsError('Checkpoint appeared during build')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    guard(identity)
    raw=out.read_bytes(); size,typ=struct.unpack_from('<II',raw,12); doc=json.loads(raw[20:20+size])
    triangles=sum(doc['accessors'][prim['indices']]['count']//3 for mesh in doc['meshes'] for prim in mesh['primitives'])
    pts=[o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
    data={'asset_id':ASSET,'status':'partial_checkpoint_not_approved','sha256':sha(out),
          'method':'Original scripted local Mixar/bpy; no external generation','sources':sources,
          'dimensions_blender_xyz_m':dims,'exported_meshes':len(doc['meshes']),'exported_triangles':triangles,
          'materials_exported':len(doc.get('materials',[])),'images_exported':len(doc.get('images',[])),
          'uv':'Wood face-local shared planar mapping, source U 0.12..0.88 and V 0.68..0.72; sources unchanged',
          'limitations':['Raw checkpoint; tangent handedness requires independent audit', 'No render, human review, engine import or runtime integration', 'Contact/intersections require independent checks', 'Artistic prop, not engineering certification']}
    with meta.open('x',encoding='utf8') as f: json.dump(data,f,indent=2); f.write('\n')
    guard(identity)
    audit={'asset_id':ASSET,'status':'raw_checkpoint_not_approved','glb':str(out.relative_to(ROOT)), 'sha256':data['sha256'],
           'dimensions_blender_xyz_m':dims,'meshes':len(doc['meshes']),'triangles':triangles,
           'materials':len(doc.get('materials',[])),'images':len(doc.get('images',[])),
           'tangent_audit':'Not yet performed; exported tangent attribute presence is not handedness verification',
           'tangent_attribute_primitives':sum('TANGENT' in prim['attributes'] for mesh in doc['meshes'] for prim in mesh['primitives']),
           'limitations':data['limitations']}
    with checkpoint.open('x',encoding='utf8') as f: json.dump(audit,f,indent=2); f.write('\n')
    guard(identity)
    print('Raw checkpoint:',out,'sha256:',data['sha256'],'triangles:',triangles)


if __name__ == '__main__':
    main()
