"""Local raw trough checkpoint: Mixar -b -P build.py -- --output <staging/name.glb>."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = (ROOT / 'output/rural-water-trough/staging').resolve()
ASSET = 'rural_water_trough'
OWNER = 'fuel-market-urban-industrial-follow-on'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(expected=None):
    claim = json.loads((ROOT / 'ferramentas/rural_water_trough/ownership.json').read_text(encoding='utf8'))
    prod = json.loads((ROOT / 'ferramentas/rural_water_trough/production.json').read_text(encoding='utf8'))
    if (claim.get('asset_id') != ASSET or claim.get('owner') != OWNER or not claim.get('token') or
        claim.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Invalid ownership; production refused')
    if (prod.get('asset_id') != ASSET or prod.get('owner') != OWNER or prod.get('status') not in
        ('claimed_production_pending', 'reserved', 'visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Invalid production status')
    identity = (claim['asset_id'], claim['owner'], claim['token'], claim['status'], prod['status'])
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
    records = json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    rec = next(a for a in records['assets'] if a['asset_id'] == 'concrete_floor_worn_001')
    if rec['license'] != 'CC0-1.0':
        raise ValueError('Unexpected material license')
    sources = []
    for role in ('diffuse', 'normal_opengl', 'roughness'):
        item = rec['maps'][role]; path = ROOT / item['path']; digest = sha(path)
        if records['factory_texture_roles'].get(item['path']) != role or digest != item['sha256']:
            raise ValueError('Source role or hash mismatch: ' + str(path))
        sources.append({'path':item['path'], 'sha256':digest, 'role':role,
                        'license':rec['license'], 'license_url':rec['license_url'],
                        'source_url':item['url']})
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mat = bpy.data.materials.new('Worn concrete'); mat.use_nodes = True
    n = mat.node_tree.nodes; links = mat.node_tree.links; bs = n.get('Principled BSDF')
    for item in sources:
        tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(ROOT / item['path']), check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if item['role'] == 'diffuse' else 'Non-Color'
        if item['role'] == 'diffuse': links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        elif item['role'] == 'roughness': links.new(tex.outputs['Color'], bs.inputs['Roughness'])
        else:
            normal = n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value = .45
            links.new(tex.outputs['Color'], normal.inputs['Color']); links.new(normal.outputs['Normal'], bs.inputs['Normal'])
    objects = []
    def mesh_obj(name, verts, faces):
        mesh = bpy.data.meshes.new(name); mesh.from_pydata(verts, [], faces); mesh.update()
        obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mat)
        bpy.context.view_layer.objects.active = obj; obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        uv = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            normal = poly.normal.normalized()
            axis = min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))), key=lambda v:abs(v.dot(normal)))
            u = (axis-normal*axis.dot(normal)).normalized(); v = normal.cross(u).normalized()
            for i in poly.loop_indices:
                pt = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (pt.dot(u)/3, pt.dot(v)/3)
        tri = obj.modifiers.new('triangulate', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
        obj.select_set(False); objects.append(obj)
    def perimeter(hx,hy,r,z):
        points=[]
        for cx,cy,start in ((hx-r,hy-r,0),(-hx+r,hy-r,90),(-hx+r,-hy+r,180),(hx-r,-hy+r,270)):
            for j in range(9):
                a=math.radians(start+j*90/8)
                points.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
        return points
    # Four closed rings: outside bottom/top, inside top/floor. Caps close the underside and interior floor.
    rings=[perimeter(1.20,.425,.20,.14),perimeter(1.20,.425,.20,.65),
           perimeter(1.10,.325,.12,.65),perimeter(1.10,.325,.12,.27)]
    count=len(rings[0]); verts=sum(rings,[]); faces=[]
    for row in range(3):
        for i in range(count):
            j=(i+1)%count
            faces.append((row*count+i,row*count+j,(row+1)*count+j,(row+1)*count+i))
    faces.append(tuple(reversed(range(count))))
    faces.append(tuple(3*count+i for i in range(count)))
    mesh_obj('Continuous_basin',verts,faces)
    def box(name,x0,x1,y0,y1,z0,z1):
        verts=[(x,y,z) for x in (x0,x1) for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))]
        faces=[(3,2,1,0),(4,5,6,7)] + [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        mesh_obj(name,verts,faces)
    box('Transverse_sleeper_L',-.80,-.58,-.39,.39,0,.14)
    box('Transverse_sleeper_R',.58,.80,-.39,.39,0,.14)
    guard(identity); STAGING.mkdir(parents=True,exist_ok=True)
    if any(x.exists() for x in (out,meta,checkpoint)): raise FileExistsError('Checkpoint appeared during build')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    guard(identity)
    raw=out.read_bytes(); size,typ=struct.unpack_from('<II',raw,12); doc=json.loads(raw[20:20+size])
    triangles=sum(doc['accessors'][prim['indices']]['count']//3 for mesh in doc['meshes'] for prim in mesh['primitives'])
    pts=[o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    bounds=[[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
    data={'asset_id':ASSET,'status':'raw_checkpoint_not_approved','sha256':sha(out),
          'method':'Original local scripted Mixar/bpy geometry; no external generation', 'sources':sources,
          'bounds_blender_xyz_m':bounds,'dimensions_blender_xyz_m':[bounds[1][i]-bounds[0][i] for i in range(3)],
          'exported_meshes':len(doc['meshes']),'exported_triangles':triangles,
          'materials_exported':len(doc.get('materials',[])),'images_exported':len(doc.get('images',[])),
          'uv':'Face-local planar mapping, whole source texture repeating; no image crop',
          'limitations':['Raw checkpoint; independent geometry and tangent audits required', 'No render, human review, engine import or runtime integration', 'Artistic prop only; no structural, sanitation, animal-health, ergonomic, load or hydraulic certification']}
    with meta.open('x',encoding='utf8') as f: json.dump(data,f,indent=2); f.write('\n')
    guard(identity)
    with checkpoint.open('x',encoding='utf8') as f: json.dump(data,f,indent=2); f.write('\n')
    guard(identity)
    print('Raw checkpoint:',out,'sha256:',data['sha256'],'triangles:',triangles)


if __name__ == '__main__':
    main()
