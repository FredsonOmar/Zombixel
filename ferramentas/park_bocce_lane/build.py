"""Original static six-box park lane; raw export into fresh owned staging only."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/park-bocce-lane/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'park_bocce_lane'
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

    # Fixed nominal contract and complete interfaces, serialized before mesh creation.
    parts = [box('Slab',[-1.6,-6,0],[1.6,6,.08],'mineral'), box('Surface',[-1.4,-5.7,.08],[1.4,5.7,.16],'ochre'), box('SideWest',[-1.6,-6,.08],[-1.4,6,.35],'mineral'), box('SideEast',[1.4,-6,.08],[1.6,6,.35],'mineral'), box('EndSouth',[-1.4,-6,.08],[1.4,-5.7,.35],'mineral'), box('EndNorth',[-1.4,5.7,.08],[1.4,6,.35],'mineral')]
    support = [{'from':'Slab','to':p['name'],'plane':'z=0.08','coordinate_axes':'xy','polygon':rect(p['bounds_xyz']['min'][0],p['bounds_xyz']['max'][0],p['bounds_xyz']['min'][1],p['bounds_xyz']['max'][1]),'coverage':'entire bottom face'} for p in parts[1:]]
    corners = [{'from':side,'to':end,'plane':plane,'coordinate_axes':'yz','polygon':rect(y0,y1,.08,.35),'coverage':'entire end-board terminal face'} for side,plane in [('SideWest','x=-1.4'),('SideEast','x=1.4')] for end,y0,y1 in [('EndSouth',-6,-5.7),('EndNorth',5.7,6)]]
    surface_edges = [{'from':'Surface','to':board,'plane':plane,'coordinate_axes':axes,'polygon':rect(a,b,.08,.16),'coverage':'entire surface vertical side face'} for board,plane,axes,a,b in [('SideWest','x=-1.4','yz',-5.7,5.7),('SideEast','x=1.4','yz',-5.7,5.7),('EndSouth','y=-5.7','xz',-1.4,1.4),('EndNorth','y=5.7','xz',-1.4,1.4)]]
    inventory = {'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not official sport dimensions or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-1.6,-6,0],'max':[1.6,6,.35]},'parts':parts,'ground_footprint_xy':rect(-1.6,1.6,-6,6),'support_interfaces':support,'board_corner_interfaces':corners,'surface_board_interfaces':surface_edges,'materials':{'mineral':{'base_color_linear':[.34,.32,.28,1],'metallic':0,'roughness':.95},'ochre':{'base_color_linear':[.42,.31,.17,1],'metallic':0,'roughness':.96}},'images':[],'limitations':['original static visual geometry only; no official sporting dimensions, safety or engineering certification','no balls, equipment, marks, lines, text, logos, fence, net, people, terrain, roof, lights, animation, physics, collision or gameplay','raw only; not audited, rendered, visually reviewed, approved, imported or integrated'],'recipe':'six closed boxes; triangulate before face-local UV and flat normals; export tangents and Y-up'}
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
    recipe={'asset_id':ASSET,'raw_sha256':hashlib.sha256(data).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(),'glb_meshes':len(doc.get('meshes',[])),'glb_primitives':sum(len(m['primitives']) for m in doc.get('meshes',[])),'glb_materials':len(doc.get('materials',[])),'glb_images':len(doc.get('images',[])),'glb_triangles':sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']),'method':'original local script-authored geometry, analytic PBR, Mixar glTF export','approval':'raw only; no QA, visual approval, engine import or integration'}
    with (target/'recipe.json').open('x',encoding='utf8') as f: json.dump(recipe,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(recipe))

if __name__=='__main__': main()
