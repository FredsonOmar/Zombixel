"""Original podium, raw local authoring in a fresh owned staging directory."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/park-award-podium/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'park_award_podium'
OWNER = 'water-tower-footbridge-continuous-structures'


def claim():
    a, p = [json.loads((HERE / n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']


def box(name, lo, hi, material):
    x,y,z = lo; X,Y,Z = hi
    return {'name':name, 'shape':'closed axis-aligned box', 'vertices_world_xyz':[[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]], 'faces':[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]], 'bounds_xyz':{'min':lo,'max':hi}, 'material':material}


def rect(a,b,c,d): return [[a,c],[b,c],[b,d],[a,d]]


def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one fresh staging output directory')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be a child of owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')
    # Fixed nominal geometry and full contact patches are written before mesh creation.
    parts = [box('Slab',[-1.65,-.70,0],[1.65,.70,.10],'slab'), box('TierLeft',[-1.5,-.6,.10],[-.5,.6,.60],'tiers'), box('TierCenter',[-.5,-.6,.10],[.5,.6,.85],'tiers'), box('TierRight',[.5,-.6,.10],[1.5,.6,.40],'tiers')]
    support = [{'from':'Slab','to':p['name'],'normal_from_to':[0,0,1],'plane':'z=0.10','coordinate_axes':'xy','polygon':rect(p['bounds_xyz']['min'][0],p['bounds_xyz']['max'][0],-.6,.6),'coverage':'entire tier bottom; positive area'} for p in parts[1:]]
    joints = [{'from':'TierLeft','to':'TierCenter','normal_from_to':[1,0,0],'plane':'x=-0.5','coordinate_axes':'yz','polygon':rect(-.6,.6,.10,.60),'coverage':'full lower tier height; positive area'}, {'from':'TierCenter','to':'TierRight','normal_from_to':[1,0,0],'plane':'x=0.5','coordinate_axes':'yz','polygon':rect(-.6,.6,.10,.40),'coverage':'full lower tier height; positive area'}]
    inventory = {'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not sport, accessibility, structural, load, safety or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-1.65,-.70,0],'max':[1.65,.70,.85]},'parts':parts,'ground_parts':['Slab'],'ground_footprint_xy':rect(-1.65,1.65,-.70,.70),'support_interfaces':support,'vertical_side_interfaces':joints,'materials':{'slab':{'description':'dark neutral mineral','base_color_linear':[.12,.13,.12,1],'metallic':0,'roughness':.95},'tiers':{'description':'muted blue-green painted mineral','base_color_linear':[.18,.32,.29,1],'metallic':0,'roughness':.90}},'images':[],'limitations':['original static visual geometry; not sports/accessibility/load/safety/engineering certification','no numbers, text, logo, medals, flags, people, handrails, stairs, terrain, roof, lights, animation, physics or gameplay','raw only; not audited, rendered, visually reviewed, approved, imported or integrated'],'recipe':'four closed boxes; triangulate before face-local UV and flat normals; export tangents and Y-up'}
    target.mkdir(parents=True,exist_ok=False)
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inventory,f,indent=2,allow_nan=False); f.write('\n')
    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats = {}
    for name,spec in inventory['materials'].items():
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
    recipe={'asset_id':ASSET,'raw_sha256':hashlib.sha256(data).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(),'glb_meshes':len(doc.get('meshes',[])),'glb_primitives':sum(len(m['primitives']) for m in doc['meshes']),'glb_materials':len(doc.get('materials',[])),'glb_images':len(doc.get('images',[])),'glb_triangles':sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']),'method':'original local script-authored geometry, analytic PBR, Mixar glTF export','approval':'raw only; no QA, visual approval, engine import or integration'}
    if (recipe['glb_meshes'],recipe['glb_primitives'],recipe['glb_materials'],recipe['glb_images'],recipe['glb_triangles']) != (4,4,2,0,48): raise ValueError('unexpected exported resource counts')
    with (target/'recipe.json').open('x',encoding='utf8') as f: json.dump(recipe,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(recipe))

if __name__=='__main__': main()
