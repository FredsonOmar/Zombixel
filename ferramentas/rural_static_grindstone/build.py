"""Original static grindstone: one raw, local Mixar authoring export."""
from pathlib import Path
import hashlib, json, math, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/rural-static-grindstone/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'rural_static_grindstone'
OWNER = 'water-tower-footbridge-continuous-structures'


def claim():
    a, p = [json.loads((HERE / n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']


def box(name, lo, hi, material):
    x,y,z=lo; X,Y,Z=hi
    return {'name':name,'shape':'closed convex axis-aligned box','vertices_world_xyz':[[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],'faces':[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],'bounds_xyz':{'min':lo,'max':hi},'material':material}


def cylinder(name, radius, low, high, material):
    ring=lambda y:[[radius*math.cos(2*math.pi*i/24),y,.80+radius*math.sin(2*math.pi*i/24)] for i in range(24)]
    vertices=ring(low)+ring(high)
    faces=[list(range(24)),list(range(24,48))]+[[i,(i+1)%24,(i+1)%24+24,i+24] for i in range(24)]
    center=(0,(low+high)/2,.80)
    # Orient every cap and side using its normal against the interior center.
    for face in faces:
        a,b,c=(vertices[i] for i in face[:3])
        u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
        n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
        if sum(n[i]*(a[i]-center[i]) for i in range(3))<0: face.reverse()
    return {'name':name,'shape':'closed convex 24-gon cylinder; flat caps and faceted sides','vertices_world_xyz':vertices,'faces':faces,'bounds_xyz':{'min':[-radius,low,.80-radius],'max':[radius,high,.80+radius]},'axis':'Y','center_xz':[0,.80],'radius':radius,'y_interval':[low,high],'angles':'2*pi*i/24, i=0..23; x=r*cos(angle), z=.80+r*sin(angle)','material':material}


def rect(x0,x1,y0,y1): return [[x0,y0],[x1,y0],[x1,y1],[x0,y1]]


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one staging destination')
    target=Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be inside owned staging')
    if target.exists(): raise FileExistsError('staging destination exists')
    token=claim()
    parts=[box('Slab',[-.60,-.65,0],[.60,.65,.10],'slab'),box('FrontPost',[-.09,-.52,.10],[.09,-.40,.95],'metal'),box('RearPost',[-.09,.40,.10],[.09,.52,.95],'metal'),cylinder('Wheel',.40,-.06,.06,'wheel'),cylinder('FrontAxle',.06,-.40,-.06,'metal'),cylinder('RearAxle',.06,.06,.40,'metal')]
    polygon=[[.06*math.cos(2*math.pi*i/24),.80+.06*math.sin(2*math.pi*i/24)] for i in range(24)]
    joints=[{'from':'Slab','to':name,'normal_from_to':[0,0,1],'plane':'z=0.10','coordinate_axes':'xy','polygon':rect(-.09,.09,lo,hi),'coverage':'full post bottom'} for name,lo,hi in [('FrontPost',-.52,-.40),('RearPost',.40,.52)]]
    joints += [{'from':a,'to':b,'normal_from_to':[0,1,0],'plane_axis':'Y','plane_value':y,'coordinate_axes':'xz','polygon':polygon,'center_xz':[0,.80],'radius':.06,'coverage':'full 24-gon axle cap'} for a,b,y in [('FrontPost','FrontAxle',-.40),('FrontAxle','Wheel',-.06),('Wheel','RearAxle',.06),('RearAxle','RearPost',.40)]]
    inventory={'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not engineering or safety','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-.60,-.65,0],'max':[.60,.65,1.20]},'parts':parts,'ground_footprints':[{'part':'Slab','plane':'z=0','coordinate_axes':'xy','polygon':rect(-.60,.60,-.65,.65),'coverage':'entire slab bottom'}],'support_interfaces':joints,'intentional_clearance':{'wheel_bottom_z':.40,'slab_top_z':.10,'gap_m':.30},'materials':{'slab':{'description':'neutral dark mineral','base_color_linear':[.19,.18,.17,1],'metallic':0,'roughness':.95},'wheel':{'description':'mid grey stone','base_color_linear':[.42,.42,.40,1],'metallic':0,'roughness':.92},'metal':{'description':'dark painted metal','base_color_linear':[.10,.11,.12,1],'metallic':0,'roughness':.78}},'images':[],'limitations':['static visual geometry only; no functional sharpener, load, machinery or safety certification','no handle, pedal, motor, water, guard, tools, blades, cables, terrain, people, text, logo, roof, lights, rotation, animation, physics, gameplay or external services','raw only; no QA, render, approval, engine import or integration'],'recipe':'six closed convex solids; triangulate before face-local UV and flat normals; export tangents and Y-up'}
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
        mesh=bpy.data.meshes.new(p['name']); mesh.from_pydata(p['vertices_world_xyz'],[],p['faces']); mesh.update()
        obj=bpy.data.objects.new(p['name'],mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[p['material']])
        bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
        uv=mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            poly.use_smooth=False; normal=poly.normal.normalized(); ref=Vector((0,0,1)) if abs(normal.z)<.9 else Vector((1,0,0))
            u=(ref-normal*ref.dot(normal)).normalized(); v=normal.cross(u)
            for li in poly.loop_indices:
                point=mesh.vertices[mesh.loops[li].vertex_index].co; uv.data[li].uv=(point.dot(u),point.dot(v))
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
