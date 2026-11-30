"""Original lifeguard chair: local raw authoring only, fresh owned staging."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/pool-lifeguard-chair/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'pool_lifeguard_chair'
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

def interface(a,b,normal,plane,axes,poly,coverage):
    return {'from':a,'to':b,'normal_from_to':normal,'plane':plane,'coordinate_axes':axes,'polygon':poly,'coverage':coverage}


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)>1: raise ValueError('expected zero or one fresh staging output directory')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING): raise ValueError('output must be a child of owned staging')
    if target.exists(): raise FileExistsError('staging output already exists')
    token = claim()
    parts=[]; ground=[]; joints=[]
    for side,x in [('Left',-.56),('Right',.56)]:
        for depth,y in [('Front',-.45),('Rear',.45)]:
            suffix=side+depth; xl=round(x-.06,2); xh=round(x+.06,2); yl=round(y-.06,2); yh=round(y+.06,2)
            fl=round(x-.16,2); fh=round(x+.16,2); gl=round(y-.16,2); gh=round(y+.16,2)
            footing='Footing'+suffix; leg='Leg'+suffix
            parts.extend([box(footing,[fl,gl,0],[fh,gh,.10],'footing'),box(leg,[xl,yl,.10],[xh,yh,1.70],'metal')])
            ground.append({'part':footing,'plane':'z=0','coordinate_axes':'xy','polygon':rect(fl,fh,gl,gh),'coverage':'entire footing bottom'})
            joints.append(interface(footing,leg,[0,0,1],'z=0.10','xy',rect(xl,xh,yl,yh),'entire leg bottom'))
            joints.append(interface(leg,'Seat',[0,0,1],'z=1.70','xy',rect(xl,xh,yl,yh),'entire leg top; only this patch of seat bottom'))
    parts.extend([box('Seat',[-.70,-.60,1.70],[.70,.60,1.82],'bluegreen'),box('Back',[-.70,.50,1.82],[.70,.60,2.50],'bluegreen')])
    joints.append(interface('Seat','Back',[0,0,1],'z=1.82','xy',rect(-.70,.70,.50,.60),'entire back bottom'))
    for side,xl,xh in [('Left',-.70,-.58),('Right',.58,.70)]:
        post='ArmPost'+side; arm='Armrest'+side
        parts.extend([box(post,[xl,-.60,1.82],[xh,-.48,2.15],'bluegreen'),box(arm,[xl,-.60,2.15],[xh,.50,2.25],'bluegreen')])
        joints.append(interface('Seat',post,[0,0,1],'z=1.82','xy',rect(xl,xh,-.60,-.48),'entire post bottom'))
        joints.append(interface(post,arm,[0,0,1],'z=2.15','xy',rect(xl,xh,-.60,-.48),'entire post top'))
        joints.append(interface(arm,'Back',[0,1,0],'y=0.50','xz',rect(xl,xh,2.15,2.25),'entire rear vertical armrest end face'))
    for i,z in enumerate([.30,.60,.90,1.20,1.50],1):
        name='Rung_'+str(i); top=round(z+.08,2)
        parts.append(box(name,[-.50,-.51,z],[.50,-.39,top],'metal'))
        joints.append(interface('LegLeftFront',name,[1,0,0],'x=-0.50','yz',rect(-.51,-.39,z,top),'entire left rung end face'))
        joints.append(interface(name,'LegRightFront',[1,0,0],'x=0.50','yz',rect(-.51,-.39,z,top),'entire right rung end face'))
    inventory={'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not safety, load, climbing, ergonomics, accessibility or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-.72,-.61,0],'max':[.72,.61,2.50]},'parts':parts,'ground_footprints':ground,'support_interfaces':joints,'intentional_openings':['underside open between supports','ladder intervals between rungs open'],'materials':{'footing':{'description':'neutral footing','base_color_linear':[.38,.37,.34,1],'metallic':0,'roughness':.95},'metal':{'description':'off-white painted metal','base_color_linear':[.78,.77,.70,1],'metallic':0,'roughness':.82},'bluegreen':{'description':'muted blue-green','base_color_linear':[.17,.34,.31,1],'metallic':0,'roughness':.88}},'images':[],'limitations':['static visual geometry only; not safety, load, climbing, ergonomics, accessibility or engineering certification','no people, pool, water, rescue gear, umbrella, text, logo, medals, terrain, roof, lights, animation, physics or gameplay','raw only; no QA, render, visual approval, engine import or integration'],'recipe':'19 closed boxes; triangulate before face-local UV and flat normals; export tangents and Y-up'}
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
