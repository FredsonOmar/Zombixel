"""Locally authored v8 cosmetic entrance. Reference used for visual comparison only."""
from pathlib import Path
import bpy, math, json, hashlib, random
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
CONTRACT=json.loads((Path(__file__).parent/'revision.json').read_text(encoding='utf8'))
OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-a'
if OUT.exists() and any((OUT/p).exists() for p in ('entrance.blend','entrance.glb','parts.json')): raise FileExistsError(f'output files already exist: {OUT}')
for key,hkey in [('reference','reference_sha256'),('baseline','baseline_sha256')]:
    if hashlib.sha256((ROOT/CONTRACT[key]).read_bytes()).hexdigest()!=CONTRACT[hkey]: raise RuntimeError(key+' hash mismatch')
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts=[]
def mat(name,c,metal=0,rough=.8):
    m=bpy.data.materials.new('V8 Entrance '+name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return m
metal=mat('cool worn gray metal',(.19,.205,.20),.58,.74)
panel=mat('lower metal panel',(.26,.275,.27),.48,.83)
seal=mat('dark seals',(.055,.061,.052),.05,.9)
white=mat('notice aged white',(.70,.68,.58),0,.96)
yellow=mat('notice pale yellow',(.72,.59,.24),0,.96)
ink=mat('notice abstract fine marks',(.36,.34,.28),0,.98)
glass=mat('authored opaque olive brown glazing approximation',(.16,.14,.09),.08,.43)
# Original analytic raster: soft nonsemantic values and quiet reflected light, not photo-derived.
rng=random.Random(4802); w=h=256
img=bpy.data.images.new('V8 Entrance authored glazing approximation',width=w,height=h,alpha=True)
pixels=[]
for j in range(h):
 for i in range(w):
    x=i/(w-1);z=j/(h-1)
    field=.014*math.sin(x*8+z*2)+.010*math.cos(z*10-x*3)+.006*math.sin(x*23+z*11)
    streak=.045*math.exp(-((z-(.72+.035*x))/.012)**2)*(0.25+0.75*math.exp(-((x-.34)/.4)**2))
    streak+=.018*math.exp(-((x-(.70+.05*z))/.022)**2)
    noise=(rng.random()-.5)*.008
    pixels.extend((max(0,.135+field+streak+noise),max(0,.116+field+streak+noise),max(0,.075+field*.65+streak*.70+noise),1))
img.pixels.foreach_set(pixels);img.pack()
n=glass.node_tree.nodes.new('ShaderNodeTexImage');n.image=img
glass.node_tree.links.new(n.outputs['Color'],glass.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
def record(o,material):
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);o.select_set(False)
    o.data.materials.append(material)
    pts=[v.co for v in o.data.vertices]
    mn=[min(p[i] for p in pts) for i in range(3)];mx=[max(p[i] for p in pts) for i in range(3)]
    env=CONTRACT['envelope_Zup']
    if any(mn[i]<env['min'][i]-1e-6 or mx[i]>env['max'][i]+1e-6 for i in range(3)): raise ValueError((o.name,mn,mx))
    parts.append({'name':o.name,'min':mn,'max':mx,'material':material.name})
def box(name,lo,hi,m):
    if any(a>=b for a,b in zip(lo,hi)):raise ValueError(name)
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
    o=bpy.context.object;o.name='V8 Entrance '+name;o.dimensions=tuple(b-a for a,b in zip(lo,hi));record(o,m)
def rod(name,a,b,r,m):
    v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2)
    o=bpy.context.object;o.name='V8 Entrance '+name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    mod=o.modifiers.new('Triangulate caps for export','TRIANGULATE');bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
    record(o,m)
def pane(name,x0,x1,z0,z1):
    # Face normal towards exterior (-Y), separate UV island spanning this pane.
    mesh=bpy.data.meshes.new(name);mesh.from_pydata([(x0,-3.315,z0),(x1,-3.315,z0),(x1,-3.315,z1),(x0,-3.315,z1)],[],[(0,1,2,3)]);mesh.update()
    uv=mesh.uv_layers.new(name='Pane UV')
    for i,coord in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=coord
    o=bpy.data.objects.new('V8 Entrance '+name,mesh);bpy.context.collection.objects.link(o);record(o,glass)
# thin backing and three lower metal panels
box('dark cosmetic backing',(-3.85,-3.27,.70),(-1.60,-3.24,3.58),seal)
for i,(a,b) in enumerate([(-3.82,-3.425),(-3.38,-2.09),(-2.045,-1.63)]):
 box('lower infill '+str(i),(a,-3.335,.735),(b,-3.29,1.65),panel)
for i,(a,b) in enumerate([(-3.82,-3.425),(-3.38,-2.09),(-2.045,-1.63)]):
 pane('lower glazing '+str(i),a,b,1.69,3.015)
 pane('transom glazing '+str(i),a,b,3.065,3.55)
# shallow narrow outer frame; no floor or wall alteration
for i,x in enumerate([-3.828,-3.40,-2.07,-1.622]):box('jamb '+str(i),(x-.022,-3.375,.70),(x+.022,-3.29,3.58),metal)
for i,z in enumerate([.72,1.66,3.04,3.56]):box('cross rail '+str(i),(-3.85,-3.375,z-.020),(-1.60,-3.29,z+.020),metal)
# Raised complete central leaf perimeter, with glazing rail distinct from outer divider.
for i,x in enumerate([-3.335,-2.135]):box('leaf raised vertical '+str(i),(x-.015,-3.402,.75),(x+.015,-3.33,3.00),metal)
for i,z in enumerate([.765,1.70,2.99]):box('leaf raised horizontal '+str(i),(-3.35,-3.403,z-.015),(-2.12,-3.33,z+.015),metal)
rod('left vertical pull',(-3.25,-3.465,1.45),(-3.25,-3.465,2.18),.012,metal)
for i,z in enumerate([1.49,2.14]):rod('pull mounting '+str(i),(-3.25,-3.46,z),(-3.25,-3.398,z),.010,metal)
# Graphic layout: nonsemantic blocks and fine short horizontal strokes; no text or symbols.
def notice(name,x,z,w,h,m):
 box(name,(x-w/2,-3.348,z-h/2),(x+w/2,-3.338,z+h/2),m)
 for k in range(3):
    zz=z+h*(.23-k*.19); width=w*(.53+.10*(k%2))
    box(name+' abstract line '+str(k),(x-w*.32,-3.350,zz),(x-w*.32+width,-3.348,zz+.004),ink)
for i,(x,z,w,h,m) in enumerate([(-3.63,2.76,.22,.25,white),(-3.63,2.48,.23,.19,white),(-3.63,2.25,.23,.17,yellow),(-2.72,2.56,.30,.18,white),(-2.72,2.26,.31,.20,yellow),(-1.82,2.77,.18,.20,white),(-1.82,2.49,.18,.18,white),(-1.82,2.26,.18,.18,white)]):notice('notice '+str(i),x,z,w,h,m)
# Preserve source, export separate parts with baked transforms.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'entrance.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'entrance.glb'),export_format='GLB',export_yup=True,export_normals=True,export_texcoords=True,export_tangents=True)
(OUT/'parts.json').write_text(json.dumps({'source_reference':CONTRACT['reference'],'reference_sha256':CONTRACT['reference_sha256'],'notes':'Locally authored opaque approximation of brown olive glazing; no photo projection, no actual transparency or interior. Z-up source-space bounds. Cosmetic closed assembly only; operation not modeled.','parts':parts},indent=2),encoding='utf8')
print('FINISHED',len(parts),'parts',OUT)
