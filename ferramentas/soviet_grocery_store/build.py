"""Original local script-authored reconstruction of the supplied grocery exterior.
Run from the repository root with Mixar 4.3.5 / bpy. Dimensions are artistic.
"""
from pathlib import Path
import bpy, json, math, hashlib, random, sys, struct
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'ferramentas/soviet_grocery_store'
CLAIM=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
assert CLAIM['asset_id']=='soviet_grocery_store' and CLAIM['status']=='reserved'
assert hashlib.sha256((ROOT/CLAIM['source_image']).read_bytes()).hexdigest()==CLAIM['source_sha256']
OUT=ROOT/'output/soviet-grocery-store/staging/soviet_grocery_store.glb'
OUT.parent.mkdir(parents=True,exist_ok=True)

# Keep this model isolated: no existing project asset or shared helper is modified.
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for material in list(bpy.data.materials): bpy.data.materials.remove(material)
random.seed(6808)

def mat(name, color, rough=.88, metal=0.0, emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    if emission:
        bs.inputs['Emission Color'].default_value=(*color,1); bs.inputs['Emission Strength'].default_value=emission
    return m

cream=mat('Aged chalk plaster',(0.61,.56,.47),.96)
cream_light=mat('Exposed pale undercoat',(.75,.70,.59),.97)
red=mat('Faded terracotta paint',(.40,.12,.085),.94)
red_dark=mat('Exposed brick and deep paint loss',(.25,.078,.052),.96)
concrete=mat('Weathered cast concrete',(.30,.29,.26),.94)
concrete_light=mat('Worn stair edges',(.43,.40,.34),.95)
roofmat=mat('Flat roof asphalt membrane',(.16,.17,.16),.97)
steel=mat('Oxidized painted steel',(.19,.20,.18),.78,.55)
steel_light=mat('Worn rail steel',(.35,.32,.27),.74,.6)
frame=mat('Dark oxidized window frames',(.12,.14,.13),.62,.34)
glass=mat('Dusty dark storefront glass',(.16,.20,.19),.24,.18)
black=mat('Deep recess',(.045,.052,.049),.98)
lightmat=mat('Warm wall-lamp diffuser',(.92,.70,.38),.55,0,1.6)
textmat=mat('Warm ivory raised sign lettering',(.78,.70,.56),.68,.15)
graffiti=mat('Faded blue-gray graffiti paint',(.19,.25,.28),.96)

created=[]
def box(name, loc, size, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new('Small worn softened edges','BEVEL'); mod.width=bevel; mod.segments=2
        mod2=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    created.append(o); return o

def cyl_between(name, a, b, radius, material, vertices=10):
    va,vb=Vector(a),Vector(b); d=vb-va
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=d.length, location=(va+vb)/2)
    o=bpy.context.object; o.name=name; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); o.data.materials.append(material); created.append(o); return o

def chip_patch(name, x, z, width, height, y, material):
    # Irregular polygons represent flaked paint, not texture scans or copied graffiti.
    n=random.choice((7,8,9,10)); verts=[]
    for i in range(n):
        a=2*math.pi*i/n; r=random.uniform(.72,1.12)
        verts.append((x+math.cos(a)*width*.5*r, y, z+math.sin(a)*height*.5*r))
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],[tuple(range(n))]); mesh.materials.append(material)
    o=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(o); created.append(o); return o

# Footprint ~13.2 x 8 m, front at -Y, single storey, no interior.
box('Low continuous concrete plinth',(0, .0, .18),(13.25,8.20,.36),concrete,.035)
# Rear and side walls. Front is deliberately assembled around real window and door openings.
box('Rear exterior wall',(0,3.90,2.25),(13.0,.22,3.80),cream,.015)
for x in (-6.39,6.39): box('End wall', (x,0,2.25),(.22,7.8,3.8),cream,.015)
# Side wall red lower band and upper/central red paint panel; keep the long volume intact.
for x in (-6.255,6.255):
    box('Side lower terracotta plinth',(x,0,.85),(.035,7.78,1.02),red,.006)
    box('Side upper terracotta remnant',(x,0,4.00),(.035,7.78,.46),red,.006)
# Front side piers, lower spandrel, roof-height band, and red sign zone.
front_y=-4.02
for x,w in [(-6.28,.42),(-4.70,.34),(-.94,.36),(.94,.36),(2.54,.32),(5.0,.30),(6.28,.42)]:
    box('Front plaster pier',(x,front_y,2.28),(w,.24,3.78),cream,.012)
box('Front parapet fascia',(0,front_y,4.40),(12.72,.25,.36),cream,.012)
box('Lower terracotta facade band',(0,front_y,.78),(12.72,.25,.88),red,.008)
# Painted red signage panel: generic English sign only; no brand or copied Cyrillic lettering.
box('Front wall infill left of entrance',(-3.20,-3.88,2.30),(5.45,.20,3.48),cream,.012)
box('Raised terracotta sign panel',(3.80,front_y-.18,3.94),(5.85,.16,.55),red,.01)
# recessed main entrance, centered; dark reveal and two framed glass leaves.
box('Entry dark recess',(0,front_y+.10,2.22),(1.75,.10,3.30),black,.008)
for x in (-.78,.78):
    box('Entrance glazed leaf',(x,front_y+.025,2.12),(.70,.07,2.55),glass,.008)
    for dx in (-.33,.33): box('Door mullion',(x+dx,front_y-.025,2.12),(.045,.055,2.61),frame,.003)
    box('Door waist rail',(x,front_y-.03,1.45),(.67,.06,.055),steel,.002)
box('Door transom glass',(0,front_y+.02,3.57),(1.52,.07,.48),glass,.006)
box('Transom rail',(0,front_y-.035,3.32),(1.60,.06,.055),frame,.002)
for x in (-.24,.24): cyl_between('Vertical door pull',(x,front_y-.10,1.45),(x,front_y-.10,1.93),.018,steel_light,8)
# Three broad display windows; each is recessed behind stone surround with dark diamond security lattice.
window_centres=(2.10,4.36,5.94)
window_widths=(1.90,1.55,1.28)
for idx,(cx,w) in enumerate(zip(window_centres,window_widths),1):
    box(f'Display window dark reveal {idx}',(cx,front_y+.105,2.25),(w,.075,2.35),black,.004)
    box(f'Display window glazing {idx}',(cx,front_y+.055,2.25),(w-.12,.04,2.18),glass,.004)
    for x in (cx-w/2,cx+w/2): box(f'Window jamb {idx}',(x,front_y-.04,2.25),(.105,.15,2.55),cream_light,.012)
    for z in (1.00,3.50): box(f'Window sill lintel {idx}',(cx,front_y-.05,z),(w+.15,.20,.12),concrete_light,.016)
    for x in (cx-w*.25,cx,cx+w*.25): box(f'Window mullion {idx}',(x,front_y-.02,2.25),(.045,.08,2.20),frame,.002)
    # diagonal mesh, clipped to rectangular pane extents
    halfw=w/2-.10; halfh=1.02; slope=.72; y=front_y-.075
    # lines clipped parametrically against x/z rectangle
    for intercept in [i*.46 for i in range(-6,7)]:
        pts=[]
        for xx in (-halfw,halfw):
            zz=slope*xx+intercept
            if -halfh<=zz<=halfh: pts.append((cx+xx,y,2.25+zz))
        for zz in (-halfh,halfh):
            xx=(zz-intercept)/slope
            if -halfw<=xx<=halfw: pts.append((cx+xx,y,2.25+zz))
        unique=[]
        for p in pts:
            if not any((Vector(p)-Vector(q)).length<1e-5 for q in unique): unique.append(p)
        if len(unique)>=2: cyl_between(f'Diamond grille rising {idx}',unique[0],unique[1],.012,steel_light,6)
    for intercept in [i*.46 for i in range(-6,7)]:
        pts=[]
        for xx in (-halfw,halfw):
            zz=-slope*xx+intercept
            if -halfh<=zz<=halfh: pts.append((cx+xx,y,2.25+zz))
        for zz in (-halfh,halfh):
            xx=(intercept-zz)/slope
            if -halfw<=xx<=halfw: pts.append((cx+xx,y,2.25+zz))
        unique=[]
        for p in pts:
            if not any((Vector(p)-Vector(q)).length<1e-5 for q in unique): unique.append(p)
        if len(unique)>=2: cyl_between(f'Diamond grille falling {idx}',unique[0],unique[1],.012,steel_light,6)
# Side window on the visible left gable/end wall.
box('Side window recess',(-6.515,-1.22,2.16),(.07,1.40,1.72),black,.006)
box('Side window glass',(-6.56,-1.22,2.16),(.035,1.26,1.57),glass,.004)
for y in (-1.91,-1.22,-.53): box('Side grille vertical',(-6.59,y,2.16),(.06,.035,1.66),steel_light,.003)
for z in (1.36,2.16,2.96): box('Side grille horizontal',(-6.59,-1.22,z),(.06,1.36,.035),steel_light,.003)
for z in (1.28,3.03): box('Side stone window trim',(-6.55,-1.22,z),(.18,1.55,.13),concrete_light,.012)
# Concrete canopy over entry with visible underside and edge fascia.
box('Entrance canopy slab',(0,-4.63,4.02),(3.18,1.42,.20),concrete,.035)
box('Canopy front fascia',(0,-5.31,3.91),(3.12,.10,.24),concrete_light,.012)
box('Canopy soffit light housing',(0,-4.78,3.90),(.52,.32,.055),steel,.015)
for x in (-1.34,1.34):
    cyl_between('Canopy diagonal brace',(x,-4.00,3.79),(x,-4.70,3.40),.045,steel,8)
# Landing, three broad steps and two simple railings.
box('Entry landing',(0,-4.62,.50),(2.65,1.22,.22),concrete,.028)
for i in range(3):
    y=-4.48-i*.38; z=.85-i*.17
    box(f'Wide concrete step {i+1}',(0,y,z),(2.55,.74,.30),concrete_light,.028)
    box(f'Step worn nosing {i+1}',(0,y-.37,z+.12),(2.54,.035,.045),cream_light,.008)
for x in (-1.45,1.45):
    cyl_between('Sloping stair handrail',(x,-4.05,1.18),(x,-5.95,.70),.035,steel_light,10)
    for y,z in [(-4.10,1.16),(-4.68,.98),(-5.30,.82),(-5.90,.70)]:
        cyl_between('Stair handrail post',(x,y,z-.55),(x,y,z),.027,steel,8)
# Roof slab, parapet, metal coping, seams, drains and restrained rooftop service units.
box('Flat structural roof',(0,0,4.30),(13.15,8.10,.22),concrete,.02)
box('Dark roof membrane',(0,0,4.435),(12.82,7.82,.055),roofmat,.01)
for x in (-6.40,6.40):
    box('Side parapet',(x,0,4.68),(.20,8.10,.62),cream,.016)
    box('Side coping',(x,0,5.01),(.29,8.20,.08),concrete_light,.018)
for y in (-4.02,4.02):
    box('Front rear parapet',(0,y,4.68),(12.85,.20,.62),cream,.016)
    box('Parapet metal coping',(0,y,5.01),(12.96,.29,.08),concrete_light,.018)
# visible seams and simple drainage at side/rear, not a complex invented rooftop plant layout
for x in (-4.8,-2.4,0,2.4,4.8): box('Roof membrane seam',(x,0,4.468),(.018,7.5,.008),steel,.002)
for x in (-6.12,6.12):
    cyl_between('Rain downpipe',(x,3.85,4.85),(x,3.85,.45),.045,steel,8)
    cyl_between('Gutter run',(x,3.78,4.94),(x,-3.75,4.94),.045,steel,8)
box('Small roof vent plinth',(2.7,-.8,4.52),(.85,.72,.12),concrete,.018)
box('Small roof service vent',(2.7,-.8,4.77),(.52,.46,.42),steel,.02)
box('Vent cap',(2.7,-.8,5.00),(.72,.62,.06),concrete_light,.014)
# Generic English sign; raised mesh text makes the actual texture-consumed words legible.
font=bpy.data.curves.new('Generic English grocery sign','FONT'); font.body='GROCERIES'; font.align_x='CENTER'; font.align_y='CENTER'; font.size=.42; font.extrude=.012; font.bevel_depth=.003
obj=bpy.data.objects.new('Raised sign GROCERIES English',font); bpy.context.collection.objects.link(obj); obj.location=(3.8,-4.34,3.94); obj.rotation_euler[0]=math.radians(90); obj.data.materials.append(textmat); bpy.context.view_layer.objects.active=obj; obj.select_set(True); bpy.ops.object.convert(target='MESH'); created.append(bpy.context.object)
# Generic abstract faded graffiti strokes on the left front pier: no words, marks or copied lettering.
for i in range(13):
    x=-5.95+(i%4)*.16; z=1.28+(i//4)*.30
    cyl_between('Abstract faded wall scrawl',(x,-4.155,z),(x+.10,-4.158,z+.16),.012,graffiti,5)
# Small industrial wall sconce on left corner.
box('Exterior lamp back plate',(-5.95,-4.18,3.10),(.22,.10,.28),steel,.025)
box('Exterior lamp warm diffuser',(-5.95,-4.27,3.10),(.12,.08,.20),lightmat,.035)
# Litter bin at stair base, perforated-looking body and lid.
box('Public litter bin body',(-2.10,-5.05,.65),(.56,.50,1.05),steel,.06)
box('Litter bin dark opening',(-2.10,-5.315,.96),(.38,.025,.13),black,.015)
box('Litter bin lid',(-2.10,-5.05,1.20),(.63,.56,.10),steel_light,.035)
for z in [.35,.49,.63,.77]: box('Litter bin perforation band',(-2.10,-5.345,z),(.39,.018,.022),black,.005)
# Natural localized paint-loss patches across wall/fascia, fixed seed and small physical offsets.
# Main cream walls: chips expose darker substrate; red band: chips expose mineral undercoat.
for side_y in (front_y-.132, -4.10, 3.80):
    for _ in range(170):
        x=random.uniform(-6.05,6.05); z=random.uniform(.55,4.22)
        if abs(x)<.98 and .65<z<3.9: continue
        w=random.choices([random.uniform(.018,.055),random.uniform(.06,.13),random.uniform(.14,.24)],[.68,.27,.05])[0]
        h=random.uniform(.025,.15)
        base=red_dark if z<1.20 or (2.0<x<6.1 and 3.1<z<4.12) else cream_light
        chip_patch('Irregular peeling paint loss',x,z,w,h,side_y,base)
# Roof/details selection includes no consumer-facing operation; Z-up metre scale.
for o in bpy.context.scene.objects:
    if o.type=='MESH':
        for p in o.data.polygons: p.use_smooth = len(p.vertices)<=4 and 'cylinder' in o.name.lower()
# Join same-material pieces to keep this static building at a modest draw-call count.
groups={}
for o in [item for item in bpy.context.scene.objects if item.type=='MESH']:
    key=o.data.materials[0].name if o.data.materials else 'Unassigned'
    groups.setdefault(key,[]).append(o)
for key,items in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for item in items: item.select_set(True)
    bpy.context.view_layer.objects.active=items[0]
    if len(items)>1: bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name='Building_'+key.replace(' ','_')
# No material consumes UVs: omit unused channels and their exporter-only float noise.
for o in [item for item in bpy.context.scene.objects if item.type=='MESH']:
    for layer in list(o.data.uv_layers): o.data.uv_layers.remove(layer)
# Export only model, textures are analytic solid materials and all labels mesh geometry.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=False,export_yup=True,export_apply=True)
# Canonicalize sub-micron exporter noise in unused UV channels to make repeat
# builds byte-stable. No material in this analytic-color model samples UVs.
raw=bytearray(OUT.read_bytes()); pos=12; json_doc=None; bin_start=None; bin_length=None
while pos < len(raw):
    length,kind=struct.unpack_from('<I4s',raw,pos); data_start=pos+8
    if kind==b'JSON': json_doc=json.loads(raw[data_start:data_start+length].decode('utf-8'))
    elif kind==b'BIN\0': bin_start=data_start; bin_length=length
    pos=data_start+length
if json_doc is None or bin_start is None: raise RuntimeError('GLB canonicalization could not find JSON/BIN chunks')
uv_accessors=set()
for mesh in json_doc.get('meshes',[]):
    for primitive in mesh.get('primitives',[]):
        uv_accessors.update(index for semantic,index in primitive.get('attributes',{}).items() if semantic.startswith('TEXCOORD_'))
for index in uv_accessors:
    accessor=json_doc['accessors'][index]
    if accessor.get('componentType')!=5126 or accessor.get('type')!='VEC2': raise RuntimeError('Unexpected UV accessor format')
    view=json_doc['bufferViews'][accessor['bufferView']]
    stride=view.get('byteStride',8); start=view.get('byteOffset',0)+accessor.get('byteOffset',0)
    for i in range(accessor['count']):
        offset=bin_start+start+i*stride
        u,v=struct.unpack_from('<ff',raw,offset)
        struct.pack_into('<ff',raw,offset,round(u,6),round(v,6))
OUT.write_bytes(raw)
# Measure generated scene and write stage metadata.
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
audit=Audit(OUT).run()
if audit['errors']: raise RuntimeError('Exported GLB validation failed: '+repr(audit['errors']))
sha=hashlib.sha256(OUT.read_bytes()).hexdigest()
meta={'asset_id':'soviet_grocery_store','label':'Mercearia soviética abandonada — exterior','sha256':sha,'meshes':audit['statistics']['meshes'],'primitives':audit['statistics']['primitives'],'triangles':audit['statistics']['triangles'],'images':audit['statistics']['images'],'dimensions_artistic_m':[13.15,8.20,5.05],'method':'Original geometry authored by local Python script using Mixar/bpy; no external generation or credits.','scope':'Exterior static, one storey; English generic sign; no real brand; no interior, collision, LOD, runtime or gameplay integration. Dimensions artistic, inferred sides/rear/roof details.','source_image':CLAIM['source_image'],'source_sha256':CLAIM['source_sha256'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'}
(OUT.parent/'model.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('BUILD_META',json.dumps(meta,ensure_ascii=False))
