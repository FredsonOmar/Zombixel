"""Original potting bench: local raw authoring only, fresh owned staging."""
from pathlib import Path
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/garden-potting-bench/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'garden_potting_bench'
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
    for side,x in [('Left',-.84),('Right',.84)]:
        for depth,y in [('Front',-.34),('Rear',.34)]:
            suffix=side+depth;xl,xh=round(x-.06,2),round(x+.06,2);yl,yh=round(y-.06,2),round(y+.06,2)
            fl,fh,gl,gh=round(x-.14,2),round(x+.14,2),round(y-.14,2),round(y+.14,2)
            footing='Footing'+suffix;leg='Leg'+suffix
            parts.extend([box(footing,[fl,gl,0],[fh,gh,.08],'footing'),box(leg,[xl,yl,.08],[xh,yh,.88],'metal')])
            ground.append({'part':footing,'plane':'z=0','coordinate_axes':'xy','polygon':rect(fl,fh,gl,gh),'coverage':'entire footing bottom'})
            joints.append(interface(footing,leg,[0,0,1],'z=0.08','xy',rect(xl,xh,yl,yh),'entire leg bottom'))
            joints.append(interface(leg,'Worktop',[0,0,1],'z=0.88','xy',rect(xl,xh,yl,yh),'entire leg top; only this patch of worktop bottom'))
            n=[1,0,0] if side=='Left' else [-1,0,0]
            joints.append(interface(leg,'LowerShelf',n,'x='+str(-.78 if side=='Left' else .78),'yz',rect(yl,yh,.28,.34),'positive rectangular shelf-end patch at this leg, not a corner edge'))
    parts.extend([box('Worktop',[-1,-.50,.88],[1,.50,.96],'woodtone'),box('LowerShelf',[-.78,-.40,.28],[.78,.40,.34],'woodtone'),box('RimLeft',[-1,-.50,.96],[-.92,.50,1.10],'woodtone'),box('RimRight',[.92,-.50,.96],[1,.50,1.10],'woodtone'),box('RimRear',[-.92,.42,.96],[.92,.50,1.10],'woodtone')])
    for name,x0,x1,y0,y1 in [('RimLeft',-1,-.92,-.50,.50),('RimRight',.92,1,-.50,.50),('RimRear',-.92,.92,.42,.50)]:
        joints.append(interface('Worktop',name,[0,0,1],'z=0.96','xy',rect(x0,x1,y0,y1),'entire rim bottom'))
    joints.append(interface('RimLeft','RimRear',[1,0,0],'x=-0.92','yz',rect(.42,.50,.96,1.10),'entire rear rim left terminal face'))
    joints.append(interface('RimRear','RimRight',[1,0,0],'x=0.92','yz',rect(.42,.50,.96,1.10),'entire rear rim right terminal face'))
    for side,xl,xh in [('Left',-.90,-.78),('Right',.78,.90)]:
        name='Upright'+side
        parts.append(box(name,[xl,.30,.96],[xh,.42,1.65],'metal'))
        joints.append(interface('Worktop',name,[0,0,1],'z=0.96','xy',rect(xl,xh,.30,.42),'entire upright bottom'))
        joints.append(interface(name,'RimRear',[0,1,0],'y=0.42','xz',rect(xl,xh,.96,1.10),'entire upright width and rear rim height'))
        joints.append(interface(name,'UpperShelf',[0,0,1],'z=1.65','xy',rect(xl,xh,.30,.42),'entire upright top; only this patch of shelf bottom'))
    parts.append(box('UpperShelf',[-1,.16,1.65],[1,.42,1.73],'woodtone'))
    assert len(parts)==16 and len(joints)==23 and len(ground)==4
    inventory={'asset_id':ASSET,'status':'raw_authoring_only','units':'metres; artistic dimensions revisable, not load, ergonomics, accessibility, gardening, safety or engineering specification','source_axes':'Z-up','export_axes':'glTF Y-up','nominal_bounds_xyz':{'min':[-1,-.50,0],'max':[1,.50,1.73]},'parts':parts,'ground_footprints':ground,'support_interfaces':joints,'intentional_openings':['front of worktop rim open','open area above lower shelf','open region between uprights above worktop'],'materials':{'footing':{'description':'neutral mineral footing','base_color_linear':[.31,.32,.30,1],'metallic':0,'roughness':.95},'metal':{'description':'dark muted painted metal','base_color_linear':[.13,.20,.19,1],'metallic':0,'roughness':.84},'woodtone':{'description':'uniform warm desaturated wood-tone factor only, not grain texture','base_color_linear':[.36,.27,.18,1],'metallic':0,'roughness':.92}},'images':[],'limitations':['static empty visual geometry only; not load, gardening, ergonomics, safety or engineering certification','no pots, soil, plants, water, taps, sink, tools, people, terrain, roof, cloth, text, logo, lights, animation, physics or gameplay','raw only; no independent QA, render, human approval, engine import or integration'],'recipe':'16 closed boxes; triangulate before face-local UV and flat normals; export tangents and Y-up'}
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
