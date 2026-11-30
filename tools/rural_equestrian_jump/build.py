"""Original static equestrian jump: one raw, local Mixar authoring export."""
from pathlib import Path
import hashlib, json, math, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/rural-equestrian-jump/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'rural_equestrian_jump'
OWNER = 'water-tower-footbridge-continuous-structures'


def claim():
    a, p = [json.loads((HERE / n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']


def box(name, lo, hi, material):
    x,y,z=lo; X,Y,Z=hi
    return {'name':name,'shape':'closed convex axis-aligned box','vertices_world_xyz':[[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],'faces':[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],'bounds_xyz':{'min':lo,'max':hi},'material':material}


def cylinder(name, center_z, material):
    ring=lambda x:[[x,.05*math.cos(2*math.pi*i/20),center_z+.05*math.sin(2*math.pi*i/20)] for i in range(20)]
    vertices=ring(-1.37)+ring(1.37)
    faces=[list(range(20)),list(range(20,40))]+[[i,(i+1)%20,(i+1)%20+20,i+20] for i in range(20)]
    center=(0,0,center_z)
    for face in faces:
        a,b,c=(vertices[i] for i in face[:3]);u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
        n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
        if sum(n[i]*(a[i]-center[i]) for i in range(3))<0:face.reverse()
    return {'name':name,'shape':'closed convex20gon cylinder; flat caps/faceted sides','vertices_world_xyz':vertices,'faces':faces,'bounds_xyz':{'min':[-1.37,-.05,center_z-.05],'max':[1.37,.05,center_z+.05]},'axis':'X','center_yz':[0,center_z],'radius':.05,'x_interval':[-1.37,1.37],'material':material}


def rect(x0,x1,y0,y1): return [[x0,y0],[x1,y0],[x1,y1],[x0,y1]]


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one staging destination')
    target=Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be inside owned staging')
    if target.exists(): raise FileExistsError('staging destination exists')
    token=claim()
    parts=[];joints=[];ground=[]
    for side,x in [('Left',-1.45),('Right',1.45)]:
        fl,fh=round(x-.20,2),round(x+.20,2);pl,ph=round(x-.08,2),round(x+.08,2)
        foot='Foot'+side;post='Post'+side
        parts.extend([box(foot,[fl,-.60,0],[fh,.60,.12],'mineral'),box(post,[pl,-.08,.12],[ph,.08,1.50],'posts')])
        ground.append({'part':foot,'plane':'z=0','polygon_xy':rect(fl,fh,-.60,.60),'coverage':'entire foot bottom'})
        joints.append({'from':foot,'to':post,'normal_from_to':[0,0,1],'plane':'z=.12','coordinate_axes':'xy','polygon':rect(pl,ph,-.08,.08),'coverage':'entire post bottom'})
    for i,z in enumerate([.50,.85,1.20],1):
        name='Rail_'+str(i);parts.append(cylinder(name,z,'rails'))
        poly=[[.05*math.cos(2*math.pi*j/20),z+.05*math.sin(2*math.pi*j/20)] for j in range(20)]
        for a,b,x in [('PostLeft',name,-1.37),(name,'PostRight',1.37)]:joints.append({'from':a,'to':b,'normal_from_to':[1,0,0],'plane_axis':'X','plane_value':x,'coordinate_axes':'yz','polygon':poly,'coverage':'entire20gon rail end cap'})
    assert len(parts)==7 and len(joints)==8
    inventory={'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic revisable not official sporting/safety/engineering','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-1.65,-.60,0],'max':[1.65,.60,1.50]},'parts':parts,'ground_footprints':ground,'support_interfaces':joints,'intentional_openings':['between three horizontal rails','below first rail','above highest rail between upright posts'],'materials':{'mineral':{'description':'neutral mineral feet','base_color_linear':[.22,.22,.20,1],'metallic':0,'roughness':.95},'posts':{'description':'muted blue-grey painted posts','base_color_linear':[.12,.23,.27,1],'metallic':0,'roughness':.85},'rails':{'description':'muted light cream rails','base_color_linear':[.70,.66,.51,1],'metallic':0,'roughness':.88}},'images':[],'limitations':['static visual only; not horse/rider safety, release, load, engineering or sport certificate','no horse/rider/saddle/equipment/arena/terrain/signs/numbers/text/logo/fence/roof/lights/movement/physics/collision/jumping function/gameplay/paidservices','rails fixed directly at post faces; no cups/mechanism or detachable simulation','raw only, no geometry QA/tangent correction/render/approval or engine integration'],'recipe':'four boxes/three closed20gon cylinders; face-local UV and flat normals; triangles before UV/tangent export; Y-up'}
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
