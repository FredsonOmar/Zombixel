"""Original static balance beam, local analytic boxes; fresh owned staging only."""
from pathlib import Path
import hashlib, json, struct, sys
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/playground-balance-beam/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
OWNER = 'water-tower-footbridge-continuous-structures'
ASSET = 'playground_balance_beam'

def claim():
    a, p = [json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved','published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def box(name, lo, hi, material):
    return {'name':name, 'shape':'oriented closed axis-aligned box', 'min_xyz':lo, 'max_xyz':hi, 'material':material}

def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one fresh staging output directory')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be a child of owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')
    parts = [box('Beam',[-1.6,-.1,.33],[1.6,.1,.45],'wood_colour'), box('LeftLeg',[-1.13,-.08,.07],[-.97,.08,.33],'metal'), box('RightLeg',[.97,-.08,.07],[1.13,.08,.33],'metal'), box('LeftPad',[-1.26,-.25,0],[-.84,.25,.07],'mineral'), box('RightPad',[.84,-.25,0],[1.26,.25,.07],'mineral')]
    contacts = []
    for side, xmin, xmax in [('Left',-1.13,-.97),('Right',.97,1.13)]:
        for below, above, z in [(side+'Pad',side+'Leg',.07),(side+'Leg','Beam',.33)]:
            contacts.append({'from':below,'to':above,'plane_z':z,'footprint_xy':{'min':[xmin,-.08],'max':[xmax,.08]},'coverage':'entire nominal leg footprint'})
    inventory = {'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic estimate revisable, not safety or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','parts':parts,'support_interfaces':contacts,'beam_overhang':'ends extend beyond both legs; beam fully covers leg tops','materials':{'wood_colour':{'base_color_linear':[.29,.19,.115,1], 'metallic':0, 'roughness':.78},'metal':{'base_color_linear':[.09,.10,.105,1], 'metallic':.65,'roughness':.6},'mineral':{'base_color_linear':[.30,.31,.29,1],'metallic':0,'roughness':.9}},'images':[],'limitations':['muted wood-coloured analytical material, no wood texture claim','static visual geometry only; no motion, person, rails, terrain, text, markings, physics, safety or gameplay certification','not imported, integrated, visually reviewed or approved'],'recipe':'five closed boxes; triangulation before face-local planar UV, flat normals and exported tangents'}
    target.mkdir(parents=True, exist_ok=False)
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inventory,f,indent=2,allow_nan=False); f.write('\n')
    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats = {}
    for name, spec in inventory['materials'].items():
        m=bpy.data.materials.new(name); m.diffuse_color=spec['base_color_linear']; m.use_nodes=True
        node=m.node_tree.nodes.get('Principled BSDF'); node.inputs['Base Color'].default_value=spec['base_color_linear']; node.inputs['Metallic'].default_value=spec['metallic']; node.inputs['Roughness'].default_value=spec['roughness']; mats[name]=m
    for p in parts:
        x,y,z=p['min_xyz']; X,Y,Z=p['max_xyz']
        verts=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
        faces=[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
        mesh=bpy.data.meshes.new(p['name']); mesh.from_pydata(verts,[],faces); mesh.update()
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
    recipe={'asset_id':ASSET,'raw_sha256':hashlib.sha256(data).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(),'glb_meshes':len(doc.get('meshes',[])),'glb_materials':len(doc.get('materials',[])),'glb_images':len(doc.get('images',[])),'glb_triangles':sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']),'method':'original local script-authored geometry, analytic PBR, Mixar glTF export','approval':'raw only; no visual approval, engine import or integration'}
    with (target/'recipe.json').open('x',encoding='utf8') as f: json.dump(recipe,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(recipe))
if __name__=='__main__': main()
