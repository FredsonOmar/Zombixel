"""Original static dry hydrant: local analytic solids, fresh staging only."""
from pathlib import Path
import json, math, sys, hashlib, struct

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
STAGING=(ROOT/'output/street-fire-hydrant/staging').resolve()
DEFAULT=STAGING/'authoring-01'
OWNER='water-tower-footbridge-continuous-structures'

def claim():
    a,p=[json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
    if not (a.get('asset_id')=='street_fire_hydrant'==p.get('asset_id') and a.get('owner')==OWNER==p.get('owner') and a.get('token') and a.get('token')==p.get('claim_token') and a.get('status') in ('reserved','published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def mul(a,s): return tuple(x*s for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    l=math.sqrt(dot(a,a)); return mul(a,1/l)

def prism(name,center,axis,radius,length,sides,material,angle=0):
    # u cross v == axis, so bottom winding reverses and top winds forward.
    axis=unit(axis); ref=(0,0,1) if abs(axis[2])<.9 else (1,0,0)
    u=unit(cross(ref,axis)); v=cross(axis,u)
    rings=[]
    for t in (-length/2,length/2):
        rings.append([add(add(center,mul(axis,t)),add(mul(u,radius*math.cos(angle+2*math.pi*i/sides)),mul(v,radius*math.sin(angle+2*math.pi*i/sides)))) for i in range(sides)])
    vertices=rings[0]+rings[1]
    faces=[list(reversed(range(sides))),list(range(sides,2*sides))]+[[i,(i+1)%sides,(i+1)%sides+sides,i+sides] for i in range(sides)]
    return dict(name=name,shape=f'{sides}-sided closed prism',center_xyz=center,axis=axis,radius=radius,length=length,material=material,vertices=vertices,faces=faces)

def box(name,lo,hi,material):
    x,y,z=lo; X,Y,Z=hi
    v=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    return dict(name=name,shape='box',material=material,vertices=v,faces=[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])

def main():
    token=claim()
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one fresh staging output directory')
    target=Path(args[0]).resolve() if args else DEFAULT
    if target==STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be a child of owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')
    # Fixed nominal solids and interfaces are fully specified before Blender geometry.
    pad=box('Pad',(-.45,-.30,0),(.45,.30,.07),'mineral')
    stem=prism('FootStem',(0,0,.13),(0,0,1),.13,.12,16,'red')
    # Hex corners at angles 0,60,... in XY: prism u=(0,1,0), v=(-1,0,0), so rotate -90 degrees.
    barrel=prism('HexBarrel',(0,0,.54),(0,0,1),.18,.70,6,'red',-math.pi/2)
    cap=prism('ClosedTopCap',(0,0,.96),(0,0,1),.13,.14,16,'red')
    parts=[pad,stem,barrel,cap]
    graph=[['Pad','FootStem'],['FootStem','HexBarrel'],['HexBarrel','ClosedTopCap']]
    contacts=[{'from':'Pad','to':'FootStem','plane_z':.07,'footprint':'16-gon radius .13 fully within pad'}, {'from':'FootStem','to':'HexBarrel','plane_z':.19,'footprint':'16-gon radius .13 fully within hex apothem'}, {'from':'HexBarrel','to':'ClosedTopCap','plane_z':.89,'footprint':'16-gon radius .13 fully within hex apothem'}]
    ap=.18*math.cos(math.pi/6)
    for label,theta in [('Front',-math.pi/2),('Right',math.pi/6),('Left',5*math.pi/6)]:
        n=(math.cos(theta),math.sin(theta),0); base=add(mul(n,ap),(0,0,.65))
        neck=prism(label+'Neck',add(base,mul(n,.065)),n,.065,.13,16,'red')
        plug=prism(label+'Plug',add(base,mul(n,.1475)),n,.075,.035,16,'dark')
        parts.extend([neck,plug]); graph.extend([['HexBarrel',neck['name']],[neck['name'],plug['name']]])
        contacts.extend([{'from':'HexBarrel','to':neck['name'],'plane_point':base,'normal':n,'footprint':'16-gon radius .065 fully contained on hex flat: half-width .09, z .585 to .715'}, {'from':neck['name'],'to':plug['name'],'plane_point':add(base,mul(n,.13)),'normal':n,'footprint':'16-gon radius .065 fully inside plug radius .075'}])
    for p in parts:
        p['bounds_xyz']={'min':[min(v[i] for v in p['vertices']) for i in range(3)],'max':[max(v[i] for v in p['vertices']) for i in range(3)]}
    inventory={'asset_id':'street_fire_hydrant','status':'raw_authoring_only','units':'metres; artistic estimate, not a safety or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','parts':parts,'support_graph':graph,'contact_footprints':contacts,'materials':{'red':{'base_color_linear':[.25,.035,.035,1],'metallic':.65,'roughness':.58},'dark':{'base_color_linear':[.075,.085,.09,1],'metallic':.55,'roughness':.65},'mineral':{'base_color_linear':[.34,.35,.33,1],'metallic':0,'roughness':.9}},'images':[],'limitations':['original generic approximation, not a manufacturer clone','closed cosmetic plugs; no openings or functional internals','no logos, text, symbols, chains, water, terrain, physics, gameplay or engine integration'],'recipe':'face-local planar UV after triangulation; flat normals; faceted closed prisms'}
    target.mkdir(parents=True,exist_ok=False)
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inventory,f,indent=2,allow_nan=False); f.write('\n')
    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats={}
    for name,spec in inventory['materials'].items():
        m=bpy.data.materials.new(name); m.diffuse_color=spec['base_color_linear']; m.use_nodes=True
        node=m.node_tree.nodes.get('Principled BSDF'); node.inputs['Base Color'].default_value=spec['base_color_linear']; node.inputs['Metallic'].default_value=spec['metallic']; node.inputs['Roughness'].default_value=spec['roughness']; mats[name]=m
    for p in parts:
        mesh=bpy.data.meshes.new(p['name']); mesh.from_pydata(p['vertices'],[],p['faces']); mesh.update()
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
    data=(target/'raw.glb').read_bytes(); _,_,_=struct.unpack_from('<4sII',data,0); size,_=struct.unpack_from('<I4s',data,12); doc=json.loads(data[20:20+size])
    recipe={'asset_id':'street_fire_hydrant','raw_sha256':hashlib.sha256(data).hexdigest(),'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(),'glb_meshes':len(doc.get('meshes',[])),'glb_materials':len(doc.get('materials',[])),'glb_images':len(doc.get('images',[])),'glb_triangles':sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']),'method':'local script-authored geometry; analytic PBR; glTF export via Mixar','approval':'not approved; no engine import or integration'}
    with (target/'recipe.json').open('x',encoding='utf8') as f: json.dump(recipe,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(recipe))
if __name__=='__main__': main()
