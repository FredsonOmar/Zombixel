"""Original static modular speed hump, locally authored; fresh staging only."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/modular-speed-hump/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'modular_speed_hump'
OWNER = 'water-tower-footbridge-continuous-structures'


def claim():
    a, p = [json.loads((HERE / n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']


def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) > 1: raise ValueError('expected zero or one fresh staging output directory')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be a child of owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')

    # Fixed world-space contract before mesh construction; polygon CCW in YZ.
    xs = [-1.8, -1.2, -.6, 0, .6, 1.2, 1.8]
    profile = [[-.30, 0], [.30, 0], [.10, .08], [-.10, .08]]
    faces = [[3,2,1,0], [4,5,6,7]] + [[i,(i+1)%4,(i+1)%4+4,i+4] for i in range(4)]
    parts = []
    for i in range(6):
        a, b = xs[i:i+2]
        vertices = [[x,y,z] for x in (a,b) for y,z in profile]
        parts.append({'name':f'Module{i+1:02d}', 'shape':'closed convex horizontal prism', 'vertices_world_xyz':vertices, 'faces':faces, 'bounds_xyz':{'min':[a,-.30,0],'max':[b,.30,.08]}, 'material':'dark_rubber_colour' if i%2 == 0 else 'muted_yellow', 'ground_footprint_xy':[[a,-.30],[b,-.30],[b,.30],[a,.30]]})
    interfaces = [{'from':f'Module{i+1:02d}', 'to':f'Module{i+2:02d}', 'plane_x':xs[i+1], 'footprint_yz':profile, 'coverage':'complete nominal trapezoid, opposite x-facing surfaces'} for i in range(5)]
    inventory = {'asset_id':ASSET,'status':'raw_authoring_only','units':'metres, artistic dimensions not a road-safety, legal, or functional specification','source_axes':'Z-up; travel along Y','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-1.8,-.30,0],'max':[1.8,.30,.08]},'profile_yz_travel_order':[[-.30,0],[-.10,.08],[.10,.08],[.30,0]],'bottom':'flat at z=0','parts':parts,'side_interfaces':interfaces,'materials':{'dark_rubber_colour':{'base_color_linear':[.045,.048,.047,1],'metallic':0,'roughness':.95},'muted_yellow':{'base_color_linear':[.58,.44,.075,1],'metallic':0,'roughness':.9}},'images':[],'limitations':['analytical PBR factors only, not a rubber scan','static visual speed hump, not a skate halfpipe or barrier','no terrain, road, baseplate, bolts, decals, text, icons, lights, people, vehicles, motion, physics, gameplay or certification','not audited, visually reviewed, approved, imported or integrated'], 'recipe':'six touching prisms; triangulation before face-local planar UV, flat normals and tangents'}
    target.mkdir(parents=True, exist_ok=False)
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inventory,f,indent=2,allow_nan=False); f.write('\n')
    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats = {}
    for name, spec in inventory['materials'].items():
        m = bpy.data.materials.new(name); m.diffuse_color = spec['base_color_linear']; m.use_nodes = True
        node = m.node_tree.nodes.get('Principled BSDF')
        node.inputs['Base Color'].default_value = spec['base_color_linear']
        node.inputs['Metallic'].default_value = spec['metallic']
        node.inputs['Roughness'].default_value = spec['roughness']
        mats[name] = m
    for p in parts:
        mesh = bpy.data.meshes.new(p['name']); mesh.from_pydata(p['vertices_world_xyz'], [], p['faces']); mesh.update()
        obj = bpy.data.objects.new(p['name'], mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[p['material']])
        bm = bmesh.new(); bm.from_mesh(mesh); bmesh.ops.triangulate(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
        uv = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            poly.use_smooth = False; normal = poly.normal.normalized()
            ref = Vector((0,0,1)) if abs(normal.z) < .9 else Vector((1,0,0))
            u = (ref-normal*ref.dot(normal)).normalized(); v = normal.cross(u)
            for li in poly.loop_indices:
                point = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (point.dot(u), point.dot(v))
    if claim() != token: raise RuntimeError('ownership changed before export')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(target/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if claim() != token: raise RuntimeError('ownership changed after export')
    data = (target/'raw.glb').read_bytes(); magic, version, total = struct.unpack_from('<4sII',data,0)
    if magic != b'glTF' or version != 2 or total != len(data): raise ValueError('invalid GLB header')
    size, kind = struct.unpack_from('<I4s',data,12)
    if kind != b'JSON': raise ValueError('missing GLB JSON')
    doc = json.loads(data[20:20+size])
    recipe = {'asset_id':ASSET,'raw_sha256':hashlib.sha256(data).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(),'glb_meshes':len(doc.get('meshes',[])),'glb_materials':len(doc.get('materials',[])),'glb_images':len(doc.get('images',[])),'glb_triangles':sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']),'method':'original local script-authored geometry, analytic PBR, Mixar glTF export','approval':'raw only; no audit, visual approval, engine import or integration'}
    with (target/'recipe.json').open('x',encoding='utf8') as f: json.dump(recipe,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(recipe))

if __name__ == '__main__': main()
