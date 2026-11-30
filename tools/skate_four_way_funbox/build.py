"""Local original five-solid funbox; raw export in fresh owned staging only."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/skate-four-way-funbox/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'skate_four_way_funbox'
OWNER = 'water-tower-footbridge-continuous-structures'

def claim():
    a, p = [json.loads((HERE / n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def rect(a,b,c,d): return [[a,c],[b,c],[b,d],[a,d]]
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sub(a,b): return [x-y for x,y in zip(a,b)]
def part(name, vertices, faces, material, ground):
    center = [sum(v[i] for v in vertices)/len(vertices) for i in range(3)]
    oriented = []
    for f in faces:
        normal = cross(sub(vertices[f[1]],vertices[f[0]]), sub(vertices[f[2]],vertices[f[0]]))
        outward = sub(vertices[f[0]],center)
        oriented.append(f if sum(x*y for x,y in zip(normal,outward)) > 0 else list(reversed(f)))
    return {'name':name,'shape':'closed convex solid','vertices_world_xyz':vertices,'faces':oriented,'bounds_xyz':{'min':[min(v[i] for v in vertices) for i in range(3)],'max':[max(v[i] for v in vertices) for i in range(3)]},'ground_footprint_xy':ground,'material':material}

def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one staging target')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output outside owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')
    # Immutable nominal world-space contract, established and serialized before mesh creation.
    verts = [[x,y,z] for z in (0,.45) for y in (-.6,.6) for x in (-.8,.8)]
    parts = [part('Plateau',verts,[[0,1,3,2],[4,5,7,6],[0,1,5,4],[1,3,7,5],[3,2,6,7],[2,0,4,6]],'plateau',rect(-.8,.8,-.6,.6))]
    faces = [[0,1,2],[3,4,5],[0,1,4,3],[1,2,5,4],[2,0,3,5]]
    for name, inner, outer in [('East',.8,1.8),('West',-.8,-1.8)]:
        vertices = [[x,y,z] for y in (-.6,.6) for x,z in [(inner,0),(outer,0),(inner,.45)]]
        parts.append(part(name,vertices,faces,'ramps',rect(min(inner,outer),max(inner,outer),-.6,.6)))
    for name, inner, outer in [('North',.6,1.6),('South',-.6,-1.6)]:
        vertices = [[x,y,z] for x in (-.8,.8) for y,z in [(inner,0),(outer,0),(inner,.45)]]
        parts.append(part(name,vertices,faces,'ramps',rect(-.8,.8,min(inner,outer),max(inner,outer))))
    joints = [{'from':'Plateau','to':name,'plane':plane,'coordinate_axes':axes,'polygon':foot,'coverage':'entire vertical rectangular ramp attachment'} for name,plane,axes,foot in [('East','x=0.8','yz',rect(-.6,.6,0,.45)),('West','x=-0.8','yz',rect(-.6,.6,0,.45)),('North','y=0.6','xz',rect(-.8,.8,0,.45)),('South','y=-0.6','xz',rect(-.8,.8,0,.45))]]
    inventory = {'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not user constraints, sport or safety engineering','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-1.8,-1.6,0],'max':[1.8,1.6,.45]},'parts':parts,'plateau_connection_footprints':joints,'materials':{'plateau':{'base_color_linear':[.34,.33,.30,1],'metallic':0,'roughness':.94},'ramps':{'base_color_linear':[.25,.24,.22,1],'metallic':0,'roughness':.96}},'images':[],'limitations':['cross footprint; four corner quadrants intentionally open','five independent convex solids, no filler; all undersides grounded','original static visual geometry only; no engineering or sport safety certification','no coping, rails, stairs, hardware, skateboard, person, terrain, text, logo, stripe, lights, animation, physics or gameplay','raw only; not audited, rendered, visually approved, imported or integrated'],'recipe':'box and four triangular prisms, triangulate before face-local planar UV, flat normals and exported tangents'}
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
