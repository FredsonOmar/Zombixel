"""Grounded survival supply crate with an articulated lid, in metres."""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/survival_supply_crate/caixa_suprimentos.glb"
doc = {"asset":{"version":"2.0","generator":"Zombixel box prop"},
       "scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"name":"Root","children":[]}],
       "meshes":[],"materials":[],"bufferViews":[],"accessors":[]}
blob = bytearray()
def accessor(values, fmt, kind, component, target=None, bounds=False):
    while len(blob)%4: blob.append(0)
    offset=len(blob)
    flat=[x for v in values for x in v] if isinstance(values[0], (tuple,list)) else values
    blob.extend(struct.pack("<"+fmt*len(flat),*flat))
    view={"buffer":0,"byteOffset":offset,"byteLength":len(blob)-offset}
    if target: view["target"]=target
    vi=len(doc["bufferViews"]);doc["bufferViews"].append(view)
    a={"bufferView":vi,"componentType":component,"count":len(values),"type":kind}
    if bounds:
        rows=values if isinstance(values[0],(tuple,list)) else [(x,) for x in values]
        a["min"]=[min(x) for x in zip(*rows)];a["max"]=[max(x) for x in zip(*rows)]
    i=len(doc["accessors"]);doc["accessors"].append(a);return i

# Flat face normals, independent vertices, outward CCW triangles.
vertices=[]; normals=[]; indices=[]
for n,u,v in [((1,0,0),(0,0,-1),(0,1,0)),((-1,0,0),(0,0,1),(0,1,0)),
               ((0,1,0),(1,0,0),(0,0,-1)),((0,-1,0),(1,0,0),(0,0,1)),
               ((0,0,1),(1,0,0),(0,1,0)),((0,0,-1),(-1,0,0),(0,1,0))]:
    i=len(vertices)
    for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
        vertices.append(tuple((n[j]+a*u[j]+b*v[j])*0.5 for j in range(3)))
        normals.append(n)
    indices.extend([i,i+1,i+2,i,i+2,i+3])
pos=accessor(vertices,"f","VEC3",5126,34962,True)
nor=accessor(normals,"f","VEC3",5126,34962)
idx=accessor(indices,"H","SCALAR",5123,34963)
def linear(x): return x/12.92 if x<=0.04045 else ((x+.055)/1.055)**2.4
def mat(name, color, rough, metal):
    c=[linear(int(color[i:i+2],16)/255) for i in (0,2,4)]
    i=len(doc["materials"])
    doc["materials"].append({"name":name,"pbrMetallicRoughness":{"baseColorFactor":c+[1],"roughnessFactor":rough,"metallicFactor":metal}})
    doc["meshes"].append({"name":name+"_Box","primitives":[{"attributes":{"POSITION":pos,"NORMAL":nor},"indices":idx,"material":i}]})
    return i
def node(name,parent,translation=(0,0,0),**kwargs):
    i=len(doc["nodes"]);doc["nodes"].append({"name":name,"translation":list(translation),**kwargs})
    doc["nodes"][parent].setdefault("children",[]).append(i)
    return i
def box(name,c,s,m,parent=0):
    assert all(x>0 for x in s)
    return node(name,parent,c,scale=list(s),mesh=m)
wood=mat("Weathered_olive_plywood","666b4c",.94,0)
wood2=mat("Faded_wood","807857",.95,0)
dark=mat("Dark_steel","343b37",.8,.55)
steel=mat("Scratched_steel","8b9084",.77,.65)
rust=mat("Oxide","75503b",.96,.1)
label=mat("Weathered_paper","cbc1a0",.94,0)
black=mat("Stencil_ink","353b31",.96,0)
canvas=mat("Canvas","a49b77",.98,0)
blue=mat("Water_bottle_blue","4e7c8b",.58,0)
cap=mat("Bottle_cap","d8d8bc",.85,0)
card=mat("Cardboard","ad8658",.97,0)
red=mat("Medical_red","894a3c",.9,0)
# Grounded wooden skids, real hollow crate body, +Z front.
for x in (-.44,0,.44):
    box(f"Skid_{x}",(x,.045,0),(.12,.09,.66),dark)
box("Bottom",(0,.12,0),(1.16,.06,.66),wood2)
for z in (-.317,.317):
    box(f"Long_wall_{z}",(0,.335,z),(1.16,.37,.045),wood)
    for y in (.205,.455):
        box(f"Rail_{z}_{y}",(0,y,z*1.09),(1.18,.062,.038),wood2)
for x in (-.557,.557):
    box(f"End_wall_{x}",(x,.335,0),(.046,.37,.59),wood)
    for y in (.205,.455):
        box(f"End_rail_{x}_{y}",(x*1.06,y,0),(.035,.062,.59),wood2)
# Corner protectors, handle grips, fasteners.
for x in (-.566,.566):
    for z in (-.326,.326):
        box(f"Corner_{x}_{z}",(x,.337,z),(.07,.366,.07),dark)
        for y in (.21,.46):
            box(f"Rivet_{x}_{z}_{y}",(x,y,z*1.12),(.018,.018,.009),steel)
    for z in (-.105,.105):
        box(f"Grip_mount_{x}_{z}",(x*1.08,.36,z),(.048,.055,.045),dark)
    box(f"Grip_{x}",(x*1.13,.36,0),(.035,.038,.25),steel)
box("Front_label",(0,.35,.342),(.29,.13,.008),label)
for i,w in enumerate((.20,.15,.18)):
    box(f"Label_line_{i}",(0,.385-i*.035,.347),(w,.012,.004),black)
# Internal divider, individually modelled and identifiable contents.
box("Divider",(-.095,.29,0),(.035,.28,.57),wood2)
# Two stepped rectangular water bottles with necks and caps.
for z in (-.13,.10):
    box(f"Bottle_body_{z}",(-.36,.272,z),(.18,.244,.17),blue)
    box(f"Bottle_shoulder_{z}",(-.36,.405,z),(.135,.027,.125),blue)
    box(f"Bottle_neck_{z}",(-.36,.427,z),(.075,.022,.075),blue)
    box(f"Bottle_cap_{z}",(-.36,.446,z),(.09,.018,.09),cap)
    box(f"Bottle_label_{z}",(-.36,.28,z+.086),(.145,.07,.006),label)
# First-aid carton, separate food cartons and folded canvas kit.
box("Medical_carton",(.15,.24,.155),(.31,.18,.22),card)
box("Medical_label",(.15,.331,.155),(.21,.006,.14),label)
box("Cross_long",(.15,.335,.155),(.036,.004,.098),red)
for x in (.109,.191):
    box(f"Cross_arm_{x}",(x,.335,.155),(.046,.004,.036),red)
for x in (.10,.35):
    box(f"Food_carton_{x}",(x,.235,-.145),(.20,.17,.18),card)
    box(f"Food_label_{x}",(x,.322,-.145),(.145,.006,.12),label)
    for j in range(3):
        box(f"Food_mark_{x}_{j}",(x,.326,-.18+j*.035),(.095,.004,.009),black)
box("Canvas_kit",(.414,.245,.155),(.18,.19,.22),canvas)
for z in (.08,.23):
    box(f"Canvas_strap_{z}",(.414,.342,z),(.185,.008,.033),dark)
# Lid pivot at rear edge, +Z extends forward, rotates up along X.
hinge=node("Lid_Hinge",0,(0,.52,-.345))
box("Lid_panel",(0,.026,.345),(1.21,.052,.72),wood,hinge)
for x in (-.57,.57):
    box(f"Lid_end_{x}",(x,.052,.345),(.06,.043,.555),wood2,hinge)
for z in (.035,.655):
    box(f"Lid_rail_{z}",(0,.053,z),(1.15,.043,.065),wood2,hinge)
for x in (-.36,.36):
    box(f"Inner_brace_{x}",(x,-.008,.345),(.07,.024,.60),wood2,hinge)
    box(f"Hinge_mount_{x}",(x,.485,-.35),(.105,.08,.025),steel)
    box(f"Hinge_leaf_{x}",(x,.024,.055),(.105,.02,.12),steel,hinge)
# Two clasp plates, separate hinged-lid counterparts.
for x in (-.40,.40):
    box(f"Clasp_base_{x}",(x,.465,.353),(.072,.085,.026),dark)
    box(f"Clasp_pin_{x}",(x,.47,.368),(.045,.018,.014),steel)
    box(f"Clasp_top_{x}",(x,.025,.701),(.072,.062,.022),steel,hinge)
for i,(x,y,w) in enumerate(((-.32,.285,.045),(-.28,.29,.028),(.43,.25,.035),(.22,.43,.05))):
    box(f"Scuff_{i}",(x,y,.341),(w,.011,.005),rust)
times=[i/30 for i in range(91)]
def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)
angles=[-105*(smooth((t-.2)/.8) if t<=1.8 else 1-smooth((t-1.8)/.8)) for t in times]
q=[(math.sin(math.radians(a)/2),0,0,math.cos(math.radians(a)/2)) for a in angles]
ti=accessor(times,"f","SCALAR",5126,bounds=True)
qi=accessor(q,"f","VEC4",5126)
doc["animations"]=[{"name":"Abrir_e_fechar","samplers":[{"input":ti,"output":qi,"interpolation":"LINEAR"}],"channels":[{"sampler":0,"target":{"node":hinge,"path":"rotation"}}]}]
doc["buffers"]=[{"byteLength":len(blob)}]
j=json.dumps(doc,separators=(",",":")).encode("utf8")
j+=b" "*((-len(j))%4);blob+=bytes((-len(blob))%4)
total=12+8+len(j)+8+len(blob)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
print(f"{OUT}: {sum('mesh' in n for n in doc['nodes'])} boxes, {len(doc['animations'])} animation, {total} bytes")
