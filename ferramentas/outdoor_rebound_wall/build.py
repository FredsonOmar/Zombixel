"""Original static outdoor wall; local authoring into a fresh owned staging directory."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/outdoor-rebound-wall/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'outdoor_rebound_wall'
OWNER = 'water-tower-footbridge-continuous-structures'


def claim():
    a, p = [json.loads((HERE / n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']


def box(name, lo, hi, material):
    x,y,z = lo; X,Y,Z = hi
    return {'name':name, 'shape':'axis-aligned convex box', 'vertices_world_xyz':[[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]], 'faces':[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]], 'bounds_xyz':{'min':lo,'max':hi}, 'material':material}


def rect(a,b,c,d):
    return [[a,c],[b,c],[b,d],[a,d]]


def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one fresh staging output directory')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be a child of owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')

    # Independent nominal geometry and fixed contact footprints precede mesh creation.
    parts = [box('Slab',[-2.2,-.45,0],[2.2,.95,.10],'slab'), box('WallLower',[-2,-.12,.10],[2,.12,1.0],'wall'), box('WallStripe',[-2,-.12,1.0],[2,.12,1.10],'stripe'), box('WallUpper',[-2,-.12,1.10],[2,.12,2.70],'wall')]
    interfaces = [{'from':'Slab','to':'WallLower','plane':'z=0.10','coordinate_axes':'xy','polygon':rect(-2,2,-.12,.12),'coverage':'entire wall bottom'}, {'from':'WallLower','to':'WallStripe','plane':'z=1.0','coordinate_axes':'xy','polygon':rect(-2,2,-.12,.12),'coverage':'entire shared face'}, {'from':'WallStripe','to':'WallUpper','plane':'z=1.10','coordinate_axes':'xy','polygon':rect(-2,2,-.12,.12),'coverage':'entire shared face'}]
    profile = [[.12,.10],[.85,.10],[.12,1.80]]
    prism_faces = [[2,1,0],[3,4,5],[0,1,4,3],[1,2,5,4],[2,0,3,5]]
    for name, a, b in [('ButtressLeft',-1.44,-1.26),('ButtressRight',1.26,1.44)]:
        parts.append({'name':name,'shape':'closed convex triangular prism','vertices_world_xyz':[[x,y,z] for x in (a,b) for y,z in profile],'faces':prism_faces,'bounds_xyz':{'min':[a,.12,.10],'max':[b,.85,1.80]},'material':'wall'})
        interfaces.append({'from':'Slab','to':name,'plane':'z=0.10','coordinate_axes':'xy','polygon':rect(a,b,.12,.85),'coverage':'entire buttress bottom'})
        for wall,z0,z1 in [('WallLower',.10,1.0),('WallStripe',1.0,1.10),('WallUpper',1.10,1.80)]:
            interfaces.append({'from':wall,'to':name,'plane':'y=0.12','coordinate_axes':'xz','polygon':rect(a,b,z0,z1),'coverage':'entire nominal vertical buttress contact segment; positive area'})
    inventory = {'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not user constraints or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-2.2,-.45,0],'max':[2.2,.95,2.70]},'parts':parts,'support_interfaces':interfaces,'ground_footprint_xy':rect(-2.2,2.2,-.45,.95),'materials':{'slab':{'base_color_linear':[.16,.18,.16,1],'metallic':0,'roughness':.94},'wall':{'base_color_linear':[.32,.37,.33,1],'metallic':0,'roughness':.9},'stripe':{'base_color_linear':[.70,.68,.53,1],'metallic':0,'roughness':.9}},'images':[],'limitations':['original static visual geometry only, not functional or engineering certification','no text, logo, ball, hoop, net, court, terrain, person, roof, lights, physics or gameplay','raw only; not audited, visually reviewed, approved, imported or integrated'], 'recipe':'six closed convex solids; triangulate before face-local UV and flat normals; export tangents and Y-up'}
    target.mkdir(parents=True,exist_ok=False)
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inventory,f,indent=2,allow_nan=False); f.write('\n')
    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats = {}
    for name, spec in inventory['materials'].items():
        m=bpy.data.materials.new(name); m.diffuse_color=spec['base_color_linear']; m.use_nodes=True
        node=m.node_tree.nodes.get('Principled BSDF'); node.inputs['Base Color'].default_value=spec['base_color_linear']; node.inputs['Metallic'].default_value=spec['metallic']; node.inputs['Roughness'].default_value=spec['roughness']; mats[name]=m
    for p in parts:
        mesh=bpy.data.meshes.new(p['name']); mesh.from_pydata(p['vertices_world_xyz'],[],p['faces']); mesh.update()
        obj=bpy.data.objects.new(p['name'],mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[p['material']])
        bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
        uv=mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            poly.use_smooth=False; normal=poly.normal.normalized()
            ref=Vector((0,0,1)) if abs(normal.z)<.9 else Vector((1,0,0))
            u=(ref-normal*ref.dot(normal)).normalized(); v=normal.cross(u)
            for li in poly.loop_indices:
                point=mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv=(point.dot(u),point.dot(v))
    if claim()!=token: raise RuntimeError('ownership changed before export')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(target/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if claim()!=token: raise RuntimeError('ownership changed after export')
    data=(target/'raw.glb').read_bytes(); magic,version,total=struct.unpack_from('<4sII',data,0)
    if magic!=b'glTF' or version!=2 or total!=len(data): raise ValueError('invalid GLB header')
    size,kind=struct.unpack_from('<I4s',data,12)
    if kind!=b'JSON': raise ValueError('missing GLB JSON')
    doc=json.loads(data[20:20+size])
    recipe={'asset_id':ASSET,'raw_sha256':hashlib.sha256(data).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(),'glb_meshes':len(doc.get('meshes',[])),'glb_materials':len(doc.get('materials',[])),'glb_images':len(doc.get('images',[])),'glb_triangles':sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']),'method':'original local script-authored geometry, analytic PBR, Mixar glTF export','approval':'raw only; no audit, visual approval, engine import or integration'}
    with (target/'recipe.json').open('x',encoding='utf8') as f: json.dump(recipe,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(recipe))

if __name__=='__main__': main()
