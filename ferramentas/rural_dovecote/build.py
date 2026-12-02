"""Local raw checkpoint: Mixar -b -P build.py -- --output <staging/raw-a.glb>."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = (ROOT / 'output/rural-dovecote/staging').resolve()
CLAIM = ROOT / 'ferramentas/rural_dovecote/ownership.json'
OWNER = 'fuel-market-urban-industrial-follow-on'
ASSET = 'rural_dovecote'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(expected=None):
    d = json.loads(CLAIM.read_text(encoding='utf8'))
    if (d.get('asset_id') != ASSET or d.get('owner') != OWNER or not d.get('token') or
            d.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Invalid ownership; production refused')
    prod = json.loads((ROOT / 'ferramentas/rural_dovecote/production.json').read_text(encoding='utf8'))
    if (prod.get('asset_id') != ASSET or prod.get('owner') != OWNER or prod.get('status') not in
            ('claimed_production_pending','reserved','visual_resource_delivered_human_engine_integration_pending')):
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
    def analytic(name, color, rough):
        m=bpy.data.materials.new(name); m.use_nodes=True
        b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
        return m
    stone=analytic('Analytical mineral plinth',(.32,.30,.27),.9)
    roof=analytic('Analytical dark roof',(.09,.085,.075),.82)
    box('Mineral_plinth',-.20,.20,-.20,.20,0,.18,stone,(0,0,1))
    box('Single_pedestal',-.10,.10,-.10,.10,.18,1.40,wood,(0,0,1))
    box('House_floor',-.45,.45,-.38,.38,1.40,1.46,wood,(1,0,0))
    for side,x0,x1 in [('left',-.45,-.39),('right',.39,.45)]:
        box('Side_'+side,x0,x1,-.38,.38,1.46,2.385,wood,(0,0,1))
    # Solid core closes all four shallow recesses and provides actual support;
    # the initial isolated backing rectangles had only edge contacts.
    box('House_core',-.39,.39,-.32,.32,1.46,2.385,wood,(0,0,1))
    # Face walls subdivided around openings; backing is set 60 mm inward.
    for face,y0,y1,by0,by1,ly0,ly1 in [('front',-.38,-.32,-.32,-.30,-.50,-.38),('rear',.32,.38,.30,.32,.38,.50)]:
        box(face+'_lower',-.39,.39,y0,y1,1.46,1.78,wood,(1,0,0))
        box(face+'_upper',-.39,.39,y0,y1,2.10,2.385,wood,(1,0,0))
        for i,(x0,x1) in enumerate([(-.39,-.30),(-.10,.10),(.30,.39)]):
            box(face+'_jamb_'+str(i),x0,x1,y0,y1,1.78,2.10,wood,(0,0,1))
        for i,(x0,x1) in enumerate([(-.30,-.10),(.10,.30)]):
            box(face+'_landing_'+str(i),x0,x1,ly0,ly1,1.74,1.78,wood,(1,0,0))
    # Closed triangular gables contact the roof underside exactly.
    def extrude(name, profile, ya, yb, mat):
        n=len(profile); verts=[(x,y,z) for y in (ya,yb) for x,z in profile]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        mesh_obj(name,verts,faces,mat,Vector((0,1,0)))
    for side,ya,yb in [('front',-.38,-.32),('rear',.32,.38)]:
        extrude('Gable_'+side,[(-.45,2.385),(.45,2.385),(0,2.61)],ya,yb,wood)
    # Mitered halves share only their ridge plane, extend 150 mm beyond walls.
    extrude('Roof_left',[(-.60,2.31),(0,2.61),(0,2.66),(-.60,2.36)],-.50,.50,roof)
    extrude('Roof_right',[(0,2.61),(.60,2.31),(.60,2.36),(0,2.66)],-.50,.50,roof)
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
