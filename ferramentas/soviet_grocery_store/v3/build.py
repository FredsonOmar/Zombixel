"""V3 facade study. Local mesh authoring, not a photo projection or service.
Old canonical/staging files are read-only inputs and never export destinations.
"""
from pathlib import Path
import bpy
from mathutils import Vector
import hashlib
import json
import math
import os
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CONTRACT=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
BASE=ROOT/CONTRACT['baseline_model']
OUT=Path(os.environ.get('GROCERY_V3_OUT',str(ROOT/CONTRACT['output']/'model'))).resolve()
ALLOWED=(ROOT/CONTRACT['output']).resolve()
OUT.relative_to(ALLOWED)
if OUT.exists(): raise FileExistsError('Fresh output directory required: '+str(OUT))
if hashlib.sha256(BASE.read_bytes()).hexdigest()!=CONTRACT['baseline_sha256']:
    raise RuntimeError('Canonical baseline drift; stop without writing')
if hashlib.sha256((ROOT/CONTRACT['reference']).read_bytes()).hexdigest()!=CONTRACT['reference_sha256']:
    raise RuntimeError('Reference drift')
claim=json.loads((HERE.parent/'ownership.json').read_text(encoding='utf-8'))
if claim.get('asset_id')!='soviet_grocery_store' or claim.get('status')!='staged_for_review':
    raise RuntimeError('Asset claim no longer allows this revision')
MAPS=ROOT/CONTRACT['output']/'maps'
map_index=json.loads((MAPS/'provenance.json').read_text(encoding='utf-8'))
for item in map_index['items']:
    if hashlib.sha256((MAPS/item['path']).read_bytes()).hexdigest()!=item['sha256']:
        raise RuntimeError('Texture input drift: '+item['path'])
OUT.mkdir(parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts=[]

def material(name,color,rough=.85,metal=0,texture=None,emission=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    m.diffuse_color=(*color,1)
    if texture:
        for suffix,socket in [('base','Base Color'),('roughness','Roughness'),('normal','Normal')]:
            p=MAPS/(texture+'-'+suffix+'.png')
            if not p.is_file():
                if texture=='glazing' and suffix!='base': continue
                raise FileNotFoundError(p)
            image=bpy.data.images.load(str(p),check_existing=True)
            if suffix!='base':image.colorspace_settings.name='Non-Color'
            tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
            if suffix=='normal':
                n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.65
                m.node_tree.links.new(tex.outputs['Color'],n.inputs['Color'])
                m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
            else:m.node_tree.links.new(tex.outputs['Color'],bs.inputs[socket])
    if emission:
        bs.inputs['Emission Color'].default_value=(*color,1)
        bs.inputs['Emission Strength'].default_value=emission
    return m

cream=material('Textured weathered mineral plaster',(.5,.46,.38),texture='cream')
red=material('Textured worn terracotta paint',(.29,.07,.04),texture='red')
stone=material('Textured stained cast concrete',(.25,.24,.20),texture='concrete')
steel=material('Dull charcoal painted metal',(.085,.09,.082),.80,.45)
rail=material('Worn steel rails and grille',(.24,.22,.18),.78,.6)
glass=material('Dusty opaque glazing - painted shelf impression',(.12,.14,.12),.36,.12,texture='glazing')
black=material('Closed dark backing',(.037,.043,.035),.91)
ivory=material('Weathered ivory raised letters',(.66,.61,.49),.86)
lamp=material('Warm frosted lamp and strip',(.88,.72,.43),.6,emission=1.2)
graffiti=material('Generic blue grey faded scrawl',(.055,.092,.125),.96)
yellow=material('Faded alarm housing',(.52,.30,.025),.88)
poster=material('Old cream notice rectangles',(.49,.43,.29),.97)


def uv_world(obj,span=(13,6)):
    # Primitive cubes arrive with UVMap; keeping it exports that stretched cube UV
    # instead of the newly authored world-scale map.
    for old in list(obj.data.uv_layers):obj.data.uv_layers.remove(old)
    uv=obj.data.uv_layers.new(name='World-scale surface UV')
    for poly in obj.data.polygons:
        n=(obj.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
        for li in poly.loop_indices:
            p=obj.matrix_world@obj.data.vertices[obj.data.loops[li].vertex_index].co
            if abs(n.z)>.6:u,v=p.x+6.5,p.y+3.4
            elif abs(n.x)>.6:u,v=p.y+6.5,p.z
            else:u,v=p.x+6.5,p.z
            uv.data[li].uv=(round(u/span[0],7),round(v/span[1],7))


def finish(obj,name,mat,bevel=0):
    obj.name=name;obj.data.materials.append(mat)
    if bevel:
        b=obj.modifiers.new('Small real edge bevel','BEVEL');b.width=bevel;b.segments=2
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.modifier_apply(modifier=b.name)
    uv_world(obj)
    if obj.type=='MESH':
        pts=[obj.matrix_world@v.co for v in obj.data.vertices]
        parts.append({'name':name,'min':[min(v[i] for v in pts) for i in range(3)],'max':[max(v[i] for v in pts) for i in range(3)],'material':mat.name})
    return obj


def box(name,lo,hi,mat,bevel=.008):
    a,b=Vector(lo),Vector(hi)
    if any(b[i]<=a[i] for i in range(3)):raise ValueError(name+' nonpositive box')
    bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2)
    obj=bpy.context.object;obj.dimensions=b-a
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(obj,name,mat,min(bevel,min(b-a)*.20))


def rod(name,a,b,r,mat,vertices=10):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d.length,location=(a+b)/2)
    o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    return finish(o,name,mat)


def face(name,verts,mat,uv=None):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.materials.append(mat)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    layer=mesh.uv_layers.new(name='Facade pane UV')
    for i,coord in enumerate(uv or [(0,0),(1,0),(1,1),(0,1)]):layer.data[i].uv=coord
    return obj


def front(name,x0,x1,z0,z1,mat,y=-3.4):
    return box(name,(x0,y-.12,z0),(x1,y+.12,z1),mat)


# Envelope is a proposal, not measured architecture. Hidden faces stay plain.
box('Continuous mineral foundation',(-6.51,-3.43,0),(6.51,3.43,.34),stone,.018)
box('Plain unseen back closure',(-6.5,3.21,.34),(6.5,3.43,4.35),cream)
box('Plain unseen right closure',(6.28,-3.4,.34),(6.5,3.4,4.35),cream)
box('Visible left cream wall',(-6.5,-3.4,.34),(-6.27,3.4,4.35),cream)
box('Visible left lower red coating',(-6.515,-3.4,.34),(-6.501,3.4,1.26),red,0)
# Front opens around the intended entry/windows instead of repeated arbitrary piers.
front('Left cream corner panel',-6.5,-4.65,.34,4.35,cream)
front('Entry red left cheek',-4.65,-3.85,.34,3.58,red)
front('Entry red right cheek',-1.60,-.72,.34,3.58,red)
front('Lower red front left',-6.5,-3.85,.34,1.27,red,y=-3.425)
front('Lower red front right',-1.60,6.5,.34,1.27,red,y=-3.425)
for i,(a,b) in enumerate([(-.72,-.52),(1.53,1.72),(3.77,3.96),(6.01,6.5)]):
    front('Storefront solid cream jamb '+str(i),a,b,1.27,3.58,cream)
front('Continuous upper red fascia',-4.65,6.08,3.58,4.35,red)
front('Right cream fascia end',6.08,6.5,3.58,4.35,cream)
# Flat lid and thin edge; no high parapet, invented vent or rear pipework.
box('Plain flat cover',(-6.49,-3.4,4.26),(6.49,3.4,4.37),stone)
box('Thin front metal coping',(-6.57,-3.55,4.35),(6.57,-3.26,4.44),stone,.012)
box('Thin left metal coping',(-6.57,-3.49,4.35),(-6.32,3.48,4.44),stone,.012)
box('Unseen right simple coping',(6.32,-3.49,4.35),(6.57,3.48,4.44),stone,.012)
box('Unseen back simple coping',(-6.5,3.26,4.35),(6.5,3.49,4.44),stone,.012)


def lattice(name,cx,y,z,w,h,side=False):
    # Fine bent diamond grid, restrained deviation rather than perfect thick X bars.
    for rising in (-1,1):
        slope=1.58*rising
        for idx in range(-14,15):
            intercept=idx*.37;points=[]
            for u in (-w/2,w/2):
                v=slope*u+intercept
                if -h/2<=v<=h/2:points.append((u,v))
            for v in (-h/2,h/2):
                u=(v-intercept)/slope
                if -w/2<u<w/2:points.append((u,v))
            if len(points)!=2:continue
            a,b=points
            segs=max(1,int(math.dist(a,b)/.19))
            chain=[]
            for j in range(segs+1):
                t=j/segs;u=a[0]+(b[0]-a[0])*t;v=a[1]+(b[1]-a[1])*t
                if j not in (0,segs):u+=.015*math.sin(j*2.4+idx)
                chain.append((cx,y+u,z+v) if side else (cx+u,y,z+v))
            for j in range(len(chain)-1):rod(name,chain[j],chain[j+1],.007,rail,6)


# Three equal full-height display bays, one slim centre mullion each.
for i,(a,b) in enumerate([(-.52,1.53),(1.72,3.77),(3.96,6.01)],1):
    front('Window opaque backing '+str(i),a,b,1.29,3.56,black,y=-3.27)
    face('Dusty display pane '+str(i),[(a+.06,-3.415,1.37),(b-.06,-3.415,1.37),(b-.06,-3.415,3.47),(a+.06,-3.415,3.47)],glass)
    for x in (a+.04,b-.04):front('Slender window frame '+str(i),x-.025,x+.025,1.33,3.52,steel,y=-3.45)
    front('Central window mullion '+str(i),(a+b)/2-.021,(a+b)/2+.021,1.34,3.51,steel,y=-3.45)
    for z in (1.33,3.51):box('Window steel horizontal '+str(i),(a,-3.50,z-.025),(b,-3.43,z+.025),steel,.003)
    lattice('Fine irregular diamond grille '+str(i),(a+b)/2,-3.53,2.42,b-a-.13,2.08)
    box('Warm reflected fluorescent strip '+str(i),(a+.28,-3.432,3.03),(b-.35,-3.419,3.075),lamp,.008)
box('Continuous storefront concrete lintel',(-.77,-3.61,3.53),(6.20,-3.36,3.65),stone,.016)
box('Continuous projecting storefront sill',(-.78,-3.66,1.21),(6.23,-3.36,1.34),stone,.018)

# Coherent closed glazed entrance with opaque lower metal panels, no centre void.
a,b=-3.85,-1.60
front('Closed entrance backing',a,b,.70,3.58,black,y=-3.20)
for i,(u,v) in enumerate([(a,a+.43),(a+.43,b-.38),(b-.38,b)]):
    face('Entrance dusty upper pane '+str(i),[(u+.035,-3.315,1.70),(v-.035,-3.315,1.70),(v-.035,-3.315,3.12),(u+.035,-3.315,3.12)],glass)
    box('Door opaque lower steel panel '+str(i),(u+.02,-3.34,.71),(v-.02,-3.28,1.70),rail,.004)
for x in (a,a+.43,b-.38,b):front('Entry upright',x-.025,x+.025,.70,3.58,steel,y=-3.35)
for z in (.72,1.70,3.13,3.58):box('Entry horizontal frame',(a,-3.385,z-.026),(b,-3.32,z+.026),steel,.004)
face('Door transom',[(a+.035,-3.31,3.17),(b-.035,-3.31,3.17),(b-.035,-3.31,3.54),(a+.035,-3.31,3.54)],glass)
rod('Entry vertical pull',(-2.05,-3.43,1.56),(-2.05,-3.43,2.08),.016,rail)
for z in (1.58,2.06):rod('Pull support',(-2.05,-3.43,z),(-2.05,-3.36,z),.011,rail)
for x,z,w,h in [(-3.62,2.72,.24,.32),(-3.62,2.29,.25,.16),(-2.70,2.23,.28,.18),(-1.77,2.64,.16,.24)]:
    box('Faded blank notice - no invented lettering',(x-w/2,-3.36,z-h/2),(x+w/2,-3.352,z+h/2),poster,.001)

# Reference entrance slab is broad, shallow and unbraced on the visible front.
box('Broad shallow concrete entry canopy',(-4.94,-4.69,3.54),(-.46,-3.25,3.78),stone,.022)
box('Canopy underside light',(-2.98,-4.13,3.50),(-2.48,-3.87,3.54),steel,.012)
box('Canopy small diffuser',(-2.92,-4.08,3.49),(-2.54,-3.92,3.505),lamp,.004)
# Solid stairs with four equal rises to the threshold, no floating slabs.
box('Solid level entrance landing',(-4.36,-4.35,0),(-1.06,-3.28,.70),stone,.015)
for i,(near,far,z,w) in enumerate([(-5.43,-5.07,.175,3.72),(-5.07,-4.71,.35,3.56),(-4.71,-4.35,.525,3.40)],1):
    box('Solid concrete tread '+str(i),(-2.71-w/2,near,0),(-2.71+w/2,far,z),stone,.012)
for x in (-4.23,-1.19):
    rod('Landing handrail',(x,-3.62,1.60),(x,-4.19,1.60),.027,rail)
    rod('Descending handrail',(x,-4.19,1.60),(x,-5.26,1.02),.027,rail)
    rod('Lower parallel guard rail',(x,-4.19,1.11),(x,-5.26,.54),.020,rail)
    for y,base,top in [(-3.65,.70,1.60),(-4.19,.70,1.60),(-5.26,.175,1.02)]:
        rod('Railing anchored upright',(x,y,base),(x,y,top),.023,steel)

# Visible side window toward the far end of the wall, with its own red patch below.
box('Red remnant below side window',(-6.53,.20,1.26),(-6.517,1.94,1.48),red,0)
box('Side window dark recess',(-6.54,.19,1.44),(-6.515,2.02,3.10),black,.004)
face('Visible side glazing',[(-6.55,1.96,1.51),(-6.55,.26,1.51),(-6.55,.26,3.03),(-6.55,1.96,3.03)],glass)
for y in (.23,1.10,1.99):rod('Side vertical frame',(-6.57,y,1.45),(-6.57,y,3.08),.025,steel)
for z in (1.44,3.10):box('Side concrete frame',(-6.66,.10,z-.05),(-6.49,2.11,z+.05),stone,.01)
lattice('Side diamond grille',-6.59,1.11,2.27,1.72,1.54,side=True)
# Visible conduit and corner lamp; hidden continuations are not invented.
for a,b in [((-6.56,2.40,3.35),(-6.56,-3.39,3.35)),((-6.56,-3.39,3.35),(-4.70,-3.55,3.35)),((-4.70,-3.55,3.35),(-4.61,-3.55,3.84))]:
    rod('Visible weathered electrical conduit',a,b,.012,steel,8)
box('Yellow visible alarm case',(-4.73,-3.65,3.87),(-4.52,-3.53,4.15),yellow,.012)
box('Lamp side mounting plate',(-6.58,-.12,2.99),(-6.51,.13,3.37),steel,.02)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(-6.66,.005,3.18))
o=bpy.context.object;o.scale=(.10,.105,.20);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);finish(o,'Oval frosted side lamp',lamp)
for y in (-.055,.055):rod('Lamp cage bars',(-6.744,y,3.01),(-6.744,y,3.35),.008,steel,6)
# Generic curved blue scrawl, no copied words or symbols.
for k in range(6):
    pts=[]
    for j in range(15):
        t=j/14*math.pi*1.7
        pts.append((-6.538,-2.48+k*.15+.13*math.sin(t),1.65+.14*k/6+.29*math.cos(t)))
    for i in range(len(pts)-1):rod('Faded abstract curved scrawl',pts[i],pts[i+1],.009,graffiti,6)
# Freestanding bin alongside the landing.
box('Dark exterior bin body',(-5.18,-4.60,.10),(-4.65,-4.10,1.10),steel,.02)
box('Bin upper opening',(-5.13,-4.635,.90),(-4.70,-4.605,1.08),black,.003)
box('Bin lid',(-5.23,-4.66,1.12),(-4.60,-4.04,1.18),rail,.02)
for x in (-5.12,-4.72):rod('Bin ground leg',(x,-4.41,0),(x,-4.41,.21),.025,rail)
for row in range(18):
    for col in range(9):
        x=-5.13+col*.047+(row%2)*.018;z=.25+row*.032
        rod('Bin shallow perforation impression',(x,-4.622,z),(x,-4.626,z),.006,black,6)

font=bpy.data.curves.new('Generic English lettering','FONT');font.body='GROCERIES'
font.align_x='CENTER';font.align_y='CENTER';font.size=.68;font.extrude=.022;font.bevel_depth=.003;font.resolution_u=8
obj=bpy.data.objects.new('Raised generic GROCERIES',font);bpy.context.collection.objects.link(obj)
obj.location=(2.77,-3.575,3.99);obj.rotation_euler=(math.pi/2,0,0)
bpy.context.view_layer.objects.active=obj;obj.select_set(True);bpy.ops.object.convert(target='MESH')
finish(bpy.context.object,'Raised generic GROCERIES',ivory)

# Apply UV-safe object transforms and join by material after modifiers.
for obj in [o for o in bpy.context.scene.objects if o.type=='MESH']:
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)

groups={}
for obj in list(bpy.context.scene.objects):
    if obj.type=='MESH':groups.setdefault(obj.data.materials[0].name,[]).append(obj)
for name,objects in sorted(groups.items()):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    if len(objects)>1:bpy.ops.object.join()
    bpy.context.object.name='Grocery - '+name
    # Freeze triangulation before computing tangent frames for exported normal maps.
    tri=bpy.context.object.modifiers.new('Export triangulation','TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=tri.name)
for image in bpy.data.images:
    if image.source=='FILE':image.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'soviet_grocery_store_v3.blend'))
bpy.ops.object.select_all(action='SELECT')
model=OUT/'soviet_grocery_store_v3.glb'
bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_tangents=True)
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
report=Audit(model).run()
(OUT/'glb-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
if report['errors']:raise RuntimeError(report['errors'])
meta={'id':'soviet_grocery_store_v3','label':'Mercearia — estudo de proporções v3','sha256':hashlib.sha256(model.read_bytes()).hexdigest(),**report['statistics'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','source_image':CONTRACT['reference'],'source_sha256':CONTRACT['reference_sha256'],'scope':'Reference-led visible facade study. Hidden faces plain unmeasured closure only. English sign. Cosmetic glazing image, no modeled interior. Original local maps, not photographic reconstruction.','method':'Local script-authored Mixar/bpy geometry and original NumPy/Pillow maps','canonical_preserved_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest()}
model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'parts.json').write_text(json.dumps(parts,indent=2)+'\n',encoding='utf-8')
print('V3_BUILD',json.dumps(meta,ensure_ascii=False))
